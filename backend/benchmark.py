#!/usr/bin/env python3
"""
Emotion Detection System Benchmarking Script

This script benchmarks the emotion detection system performance including:
- Model inference latency
- Face detection speed
- End-to-end pipeline performance
- Memory usage
- GPU utilization (if available)
"""

import time
import numpy as np
import cv2
import torch
import psutil
import GPUtil
from typing import List, Dict, Tuple
import json
import argparse
from pathlib import Path
import logging
import matplotlib.pyplot as plt
from datetime import datetime

# Import our modules
from app.services.face_detector import FaceDetector
from app.services.emotion_detector import EmotionDetector
from app.services.inference_worker import InferenceWorker, InferenceManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PerformanceBenchmark:
    """Comprehensive benchmarking suite for emotion detection system"""

    def __init__(self, model_path: str = None, device: str = 'auto'):
        self.model_path = model_path
        self.device = device
        self.results = {}

        # Initialize components
        self.face_detector = FaceDetector('mtcnn')
        self.emotion_detector = EmotionDetector(model_path, device)

        # Test data
        self.test_images = []
        self.load_test_images()

    def load_test_images(self):
        """Load test images for benchmarking"""
        # Generate synthetic test images of different sizes
        sizes = [(224, 224), (480, 640), (720, 1280), (1080, 1920)]

        for width, height in sizes:
            # Create random RGB image
            img = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)

            # Add some face-like features (simple rectangles for testing)
            face_size = min(width, height) // 4
            x = width // 2 - face_size // 2
            y = height // 2 - face_size // 2

            # Face region
            img[y:y + face_size, x:x + face_size] = [200, 180, 160]  # Skin tone

            # Eyes
            eye_y = y + face_size // 3
            img[eye_y:eye_y + 10, x + face_size // 4:x + face_size // 4 + 15] = [50, 50, 50]
            img[eye_y:eye_y + 10, x + 3 * face_size // 4 - 15:x + 3 * face_size // 4] = [50, 50, 50]

            self.test_images.append({
                'image': img,
                'size': f"{width}x{height}",
                'pixels': width * height
            })

        logger.info(f"Generated {len(self.test_images)} test images")

    def benchmark_face_detection(self, iterations: int = 100) -> Dict:
        """Benchmark face detection performance"""
        logger.info("Benchmarking face detection...")

        results = {
            'times': [],
            'faces_detected': [],
            'by_resolution': {}
        }

        for test_img in self.test_images:
            img = test_img['image']
            size = test_img['size']

            resolution_times = []
            resolution_faces = []

            for i in range(iterations // len(self.test_images)):
                start_time = time.time()
                faces = self.face_detector.detect_faces(img)
                end_time = time.time()

                detection_time = (end_time - start_time) * 1000  # milliseconds
                resolution_times.append(detection_time)
                resolution_faces.append(len(faces))

                results['times'].append(detection_time)
                results['faces_detected'].append(len(faces))

            results['by_resolution'][size] = {
                'avg_time': np.mean(resolution_times),
                'std_time': np.std(resolution_times),
                'avg_faces': np.mean(resolution_faces),
                'pixels': test_img['pixels']
            }

        # Overall statistics
        results['stats'] = {
            'avg_time': np.mean(results['times']),
            'std_time': np.std(results['times']),
            'min_time': np.min(results['times']),
            'max_time': np.max(results['times']),
            'p50_time': np.percentile(results['times'], 50),
            'p95_time': np.percentile(results['times'], 95),
            'p99_time': np.percentile(results['times'], 99)
        }

        return results

    def benchmark_emotion_detection(self, iterations: int = 100) -> Dict:
        """Benchmark emotion detection performance"""
        logger.info("Benchmarking emotion detection...")

        # Create synthetic face crops
        face_crops = []
        for i in range(10):
            face_crop = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
            face_crops.append(face_crop)

        results = {
            'single_inference': [],
            'batch_inference': {},
            'memory_usage': []
        }

        # Single inference benchmark
        for i in range(iterations):
            face_crop = face_crops[i % len(face_crops)]

            # Memory before
            process = psutil.Process()
            mem_before = process.memory_info().rss / 1024 / 1024  # MB

            start_time = time.time()
            predictions = self.emotion_detector.predict_single(face_crop)
            end_time = time.time()

            # Memory after
            mem_after = process.memory_info().rss / 1024 / 1024  # MB

            inference_time = (end_time - start_time) * 1000  # milliseconds
            results['single_inference'].append(inference_time)
            results['memory_usage'].append(mem_after - mem_before)

        # Batch inference benchmark
        batch_sizes = [1, 2, 4, 8, 16, 32]
        for batch_size in batch_sizes:
            batch_times = []
            batch_crops = face_crops[:batch_size] * (batch_size // len(face_crops) + 1)
            batch_crops = batch_crops[:batch_size]

            for i in range(iterations // 10):  # Fewer iterations for batch
                start_time = time.time()
                predictions = self.emotion_detector.predict_batch(batch_crops)
                end_time = time.time()

                batch_time = (end_time - start_time) * 1000  # milliseconds
                per_image_time = batch_time / batch_size
                batch_times.append(per_image_time)

            results['batch_inference'][batch_size] = {
                'avg_time_per_image': np.mean(batch_times),
                'std_time': np.std(batch_times),
                'throughput': 1000 / np.mean(batch_times)  # images per second
            }

        # Overall statistics
        results['single_stats'] = {
            'avg_time': np.mean(results['single_inference']),
            'std_time': np.std(results['single_inference']),
            'min_time': np.min(results['single_inference']),
            'max_time': np.max(results['single_inference']),
            'p50_time': np.percentile(results['single_inference'], 50),
            'p95_time': np.percentile(results['single_inference'], 95),
            'p99_time': np.percentile(results['single_inference'], 99),
            'throughput': 1000 / np.mean(results['single_inference'])
        }

        return results

    def benchmark_end_to_end(self, iterations: int = 50) -> Dict:
        """Benchmark end-to-end pipeline performance"""
        logger.info("Benchmarking end-to-end pipeline...")

        results = {
            'pipeline_times': [],
            'breakdown': {
                'face_detection': [],
                'emotion_inference': [],
                'processing_overhead': []
            }
        }

        for i in range(iterations):
            img = self.test_images[i % len(self.test_images)]['image']

            # Start timing
            total_start = time.time()

            # Face detection
            face_start = time.time()
            faces = self.face_detector.detect_faces(img)
            face_end = time.time()

            face_time = (face_end - face_start) * 1000
            results['breakdown']['face_detection'].append(face_time)

            if faces:
                # Face alignment and emotion detection
                emotion_start = time.time()

                face_crops = []
                for face in faces[:3]:  # Limit to 3 faces for benchmarking
                    face_crop = self.face_detector.align_face(img, face)
                    if face_crop is not None:
                        face_crops.append(face_crop)

                if face_crops:
                    predictions = self.emotion_detector.predict_batch(face_crops)

                emotion_end = time.time()
                emotion_time = (emotion_end - emotion_start) * 1000
            else:
                emotion_time = 0

            results['breakdown']['emotion_inference'].append(emotion_time)

            # End timing
            total_end = time.time()
            total_time = (total_end - total_start) * 1000

            processing_overhead = total_time - face_time - emotion_time
            results['breakdown']['processing_overhead'].append(processing_overhead)
            results['pipeline_times'].append(total_time)

        # Statistics
        results['stats'] = {
            'avg_total_time': np.mean(results['pipeline_times']),
            'std_total_time': np.std(results['pipeline_times']),
            'p95_total_time': np.percentile(results['pipeline_times'], 95),
            'avg_face_detection': np.mean(results['breakdown']['face_detection']),
            'avg_emotion_inference': np.mean(results['breakdown']['emotion_inference']),
            'avg_processing_overhead': np.mean(results['breakdown']['processing_overhead'])
        }

        return results

    def benchmark_memory_usage(self) -> Dict:
        """Benchmark memory usage patterns"""
        logger.info("Benchmarking memory usage...")

        process = psutil.Process()

        # Baseline memory
        baseline_memory = process.memory_info().rss / 1024 / 1024  # MB

        results = {
            'baseline_memory': baseline_memory,
            'peak_memory': baseline_memory,
            'memory_timeline': []
        }

        # Process multiple images and track memory
        for i in range(100):
            img = self.test_images[i % len(self.test_images)]['image']

            # Detect faces and emotions
            faces = self.face_detector.detect_faces(img)
            if faces:
                face_crops = []
                for face in faces:
                    face_crop = self.face_detector.align_face(img, face)
                    if face_crop is not None:
                        face_crops.append(face_crop)

                if face_crops:
                    self.emotion_detector.predict_batch(face_crops)

            # Check memory
            current_memory = process.memory_info().rss / 1024 / 1024  # MB
            results['memory_timeline'].append(current_memory)
            results['peak_memory'] = max(results['peak_memory'], current_memory)

        results['memory_increase'] = results['peak_memory'] - baseline_memory
        results['avg_memory'] = np.mean(results['memory_timeline'])

        return results

    def benchmark_gpu_usage(self) -> Dict:
        """Benchmark GPU usage if available"""
        if not torch.cuda.is_available():
            return {'gpu_available': False}

        logger.info("Benchmarking GPU usage...")

        results = {
            'gpu_available': True,
            'gpu_memory_timeline': [],
            'gpu_utilization': []
        }

        try:
            gpus = GPUtil.getGPUs()
            if not gpus:
                return {'gpu_available': False}

            gpu = gpus[0]  # Use first GPU

            # Run inference loop and monitor GPU
            for i in range(50):
                img = self.test_images[i % len(self.test_images)]['image']

                faces = self.face_detector.detect_faces(img)
                if faces:
                    face_crops = []
                    for face in faces:
                        face_crop = self.face_detector.align_face(img, face)
                        if face_crop is not None:
                            face_crops.append(face_crop)

                    if face_crops:
                        self.emotion_detector.predict_batch(face_crops)

                # Sample GPU metrics
                gpu.update()
                results['gpu_memory_timeline'].append(gpu.memoryUsed)
                results['gpu_utilization'].append(gpu.load * 100)

            results['peak_gpu_memory'] = max(results['gpu_memory_timeline'])
            results['avg_gpu_utilization'] = np.mean(results['gpu_utilization'])

        except Exception as e:
            logger.error(f"GPU benchmarking error: {e}")
            results['error'] = str(e)

        return results

    def run_comprehensive_benchmark(self) -> Dict:
        """Run all benchmarks and compile results"""
        logger.info("Starting comprehensive benchmark...")

        timestamp = datetime.now().isoformat()
        system_info = self.get_system_info()

        results = {
            'timestamp': timestamp,
            'system_info': system_info,
            'face_detection': self.benchmark_face_detection(),
            'emotion_detection': self.benchmark_emotion_detection(),
            'end_to_end': self.benchmark_end_to_end(),
            'memory_usage': self.benchmark_memory_usage(),
            'gpu_usage': self.benchmark_gpu_usage()
        }

        # Calculate overall performance score
        results['performance_score'] = self.calculate_performance_score(results)

        return results

    def get_system_info(self) -> Dict:
        """Get system information"""
        return {
            'cpu_count': psutil.cpu_count(),
            'memory_total': psutil.virtual_memory().total / 1024 / 1024 / 1024,  # GB
            'python_version': f"{psutil.version_info}",
            'torch_version': torch.__version__,
            'cuda_available': torch.cuda.is_available(),
            'device': str(self.emotion_detector.device)
        }

    def calculate_performance_score(self, results: Dict) -> Dict:
        """Calculate overall performance score"""
        score = {
            'face_detection_score': 0,
            'emotion_detection_score': 0,
            'end_to_end_score': 0,
            'memory_efficiency_score': 0,
            'overall_score': 0
        }

        # Face detection score (based on speed)
        face_time = results['face_detection']['stats']['avg_time']
        if face_time < 50:  # < 50ms is excellent
            score['face_detection_score'] = 100
        elif face_time < 100:  # < 100ms is good
            score['face_detection_score'] = 80
        elif face_time < 200:  # < 200ms is fair
            score['face_detection_score'] = 60
        else:
            score['face_detection_score'] = 40

        # Emotion detection score (based on throughput)
        emotion_throughput = results['emotion_detection']['single_stats']['throughput']
        if emotion_throughput > 20:  # > 20 FPS is excellent
            score['emotion_detection_score'] = 100
        elif emotion_throughput > 10:  # > 10 FPS is good
            score['emotion_detection_score'] = 80
        elif emotion_throughput > 5:  # > 5 FPS is fair
            score['emotion_detection_score'] = 60
        else:
            score['emotion_detection_score'] = 40

        # End-to-end score (based on total time)
        total_time = results['end_to_end']['stats']['avg_total_time']
        if total_time < 300:  # < 300ms is excellent
            score['end_to_end_score'] = 100
        elif total_time < 500:  # < 500ms is good
            score['end_to_end_score'] = 80
        elif total_time < 1000:  # < 1s is fair
            score['end_to_end_score'] = 60
        else:
            score['end_to_end_score'] = 40

        # Memory efficiency score
        memory_increase = results['memory_usage']['memory_increase']
        if memory_increase < 100:  # < 100MB increase is excellent
            score['memory_efficiency_score'] = 100
        elif memory_increase < 300:  # < 300MB is good
            score['memory_efficiency_score'] = 80
        elif memory_increase < 500:  # < 500MB is fair
            score['memory_efficiency_score'] = 60
        else:
            score['memory_efficiency_score'] = 40

        # Overall score (weighted average)
        weights = [0.25, 0.35, 0.25, 0.15]  # Emphasize emotion detection
        scores = [
            score['face_detection_score'],
            score['emotion_detection_score'],
            score['end_to_end_score'],
            score['memory_efficiency_score']
        ]

        score['overall_score'] = sum(w * s for w, s in zip(weights, scores))

        return score

    def save_results(self, results: Dict, output_file: str = 'benchmark_results.json'):
        """Save benchmark results to file"""
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)

        logger.info(f"Benchmark results saved to {output_file}")

    def generate_report(self, results: Dict, output_file: str = 'benchmark_report.txt'):
        """Generate human-readable benchmark report"""

        report_lines = [
            "=" * 60,
            "EMOTION DETECTION SYSTEM BENCHMARK REPORT",
            "=" * 60,
            f"Timestamp: {results['timestamp']}",
            f"Device: {results['system_info']['device']}",
            f"CPU Cores: {results['system_info']['cpu_count']}",
            f"Total Memory: {results['system_info']['memory_total']:.2f} GB",
            "",
            "PERFORMANCE SCORES:",
            "-" * 20,
            f"Face Detection:     {results['performance_score']['face_detection_score']:.0f}/100",
            f"Emotion Detection:  {results['performance_score']['emotion_detection_score']:.0f}/100",
            f"End-to-End:         {results['performance_score']['end_to_end_score']:.0f}/100",
            f"Memory Efficiency:  {results['performance_score']['memory_efficiency_score']:.0f}/100",
            f"Overall Score:      {results['performance_score']['overall_score']:.0f}/100",
            "",
            "DETAILED RESULTS:",
            "-" * 20,
            "",
            "Face Detection:",
            f"  Average Time: {results['face_detection']['stats']['avg_time']:.2f} ms",
            f"  95th Percentile: {results['face_detection']['stats']['p95_time']:.2f} ms",
            f"  Standard Deviation: {results['face_detection']['stats']['std_time']:.2f} ms",
            "",
            "Emotion Detection:",
            f"  Average Time: {results['emotion_detection']['single_stats']['avg_time']:.2f} ms",
            f"  Throughput: {results['emotion_detection']['single_stats']['throughput']:.2f} FPS",
            f"  95th Percentile: {results['emotion_detection']['single_stats']['p95_time']:.2f} ms",
            "",
            "End-to-End Pipeline:",
            f"  Average Total Time: {results['end_to_end']['stats']['avg_total_time']:.2f} ms",
            f"  Face Detection: {results['end_to_end']['stats']['avg_face_detection']:.2f} ms",
            f"  Emotion Inference: {results['end_to_end']['stats']['avg_emotion_inference']:.2f} ms",
            f"  Processing Overhead: {results['end_to_end']['stats']['avg_processing_overhead']:.2f} ms",
            "",
            "Memory Usage:",
            f"  Baseline: {results['memory_usage']['baseline_memory']:.2f} MB",
            f"  Peak: {results['memory_usage']['peak_memory']:.2f} MB",
            f"  Increase: {results['memory_usage']['memory_increase']:.2f} MB",
            ""
        ]

        # GPU information if available
        if results['gpu_usage']['gpu_available']:
            report_lines.extend([
                "GPU Usage:",
                f"  Peak Memory: {results['gpu_usage'].get('peak_gpu_memory', 0):.2f} MB",
                f"  Average Utilization: {results['gpu_usage'].get('avg_gpu_utilization', 0):.2f}%",
                ""
            ])

        # Batch inference results
        report_lines.extend([
            "Batch Inference Performance:",
        ])

        for batch_size, stats in results['emotion_detection']['batch_inference'].items():
            report_lines.append(
                f"  Batch Size {batch_size}: {stats['avg_time_per_image']:.2f} ms/image, {stats['throughput']:.2f} FPS")

        report_lines.append("")
        report_lines.append("=" * 60)

        # Write report
        with open(output_file, 'w') as f:
            f.write('\n'.join(report_lines))

        # Also print to console
        for line in report_lines:
            print(line)

        logger.info(f"Benchmark report saved to {output_file}")


def main():
    parser = argparse.ArgumentParser(description='Benchmark emotion detection system')
    parser.add_argument('--model-path', type=str, help='Path to emotion detection model')
    parser.add_argument('--device', type=str, default='auto', choices=['auto', 'cpu', 'cuda'],
                        help='Device to use for inference')
    parser.add_argument('--output-dir', type=str, default='./benchmark_results',
                        help='Output directory for results')
    parser.add_argument('--iterations', type=int, default=100,
                        help='Number of iterations for each benchmark')

    args = parser.parse_args()

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Initialize benchmark
    benchmark = PerformanceBenchmark(args.model_path, args.device)

    # Run comprehensive benchmark
    results = benchmark.run_comprehensive_benchmark()

    # Save results
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = output_dir / f"benchmark_results_{timestamp}.json"
    report_file = output_dir / f"benchmark_report_{timestamp}.txt"

    benchmark.save_results(results, str(results_file))
    benchmark.generate_report(results, str(report_file))

    print(f"\nBenchmark completed successfully!")
    print(f"Results saved to: {results_file}")
    print(f"Report saved to: {report_file}")
    print(f"Overall Performance Score: {results['performance_score']['overall_score']:.0f}/100")


if __name__ == "__main__":
    main()
