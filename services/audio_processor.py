"""
Audio Processor Service

Handles all audio processing operations including:
- WAV file loading and parsing
- Waveform data extraction
- Audio filtering (low-pass)
- Change detection
- Spectrum analysis (DFT)
"""

import numpy as np
import soundfile as sf
from scipy import signal
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class AudioProcessor:
    """
    Service class for audio processing operations.
    """

    def __init__(self, upload_folder: Path):
        """
        Initialize the AudioProcessor.

        Args:
            upload_folder: Path to the folder containing uploaded audio files
        """
        self.upload_folder = upload_folder
        self._current_data: Optional[np.ndarray] = None
        self._current_sample_rate: Optional[int] = None

    def load_wav(self, file_id: str) -> Dict:
        """
        Load a WAV file and extract its metadata and audio data.

        Args:
            file_id: Unique identifier for the uploaded file

        Returns:
            Dictionary containing:
                - sample_rate: Sampling rate in Hz
                - channels: Number of audio channels (1=mono, 2=stereo)
                - duration: Duration in seconds
                - bit_depth: Bit depth of the audio
                - samples: Raw audio data as numpy array

        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file is not a valid WAV file
        """
        file_path = self.upload_folder / f"{file_id}.wav"

        if not file_path.exists():
            raise FileNotFoundError(f"Audio file not found: {file_id}")

        try:
            # Read the WAV file
            data, sample_rate = sf.read(str(file_path))

            # Determine number of channels
            if len(data.shape) == 1:
                channels = 1
                samples = data.reshape(-1, 1)
            else:
                channels = data.shape[1]
                samples = data

            duration = len(samples) / sample_rate

            # Store current data for processing
            self._current_data = samples
            self._current_sample_rate = sample_rate

            metadata = {
                'sample_rate': sample_rate,
                'channels': channels,
                'duration': duration,
                'bit_depth': 16,  # Default assumption
                'samples': samples
            }

            logger.info(f"Loaded WAV file: {file_id}, {channels}ch, {sample_rate}Hz, {duration:.2f}s")
            return metadata

        except Exception as e:
            logger.error(f"Error loading WAV file {file_id}: {e}")
            raise ValueError(f"Invalid WAV file: {str(e)}")

    def get_waveform_data(self, file_id: str, max_points: int = 10000) -> Dict:
        """
        Get waveform data for visualization with adaptive downsampling.

        Args:
            file_id: Unique identifier for the uploaded file
            max_points: Maximum number of points to return (for performance)

        Returns:
            Dictionary containing:
                - time: Time array in seconds
                - samples: Downsampled audio samples (list of arrays per channel)
                - channels: Number of channels
        """
        # Load data if not already loaded
        if self._current_data is None or self._current_sample_rate is None:
            self.load_wav(file_id)

        samples = self._current_data
        sample_rate = self._current_sample_rate
        channels = samples.shape[1]
        total_samples = samples.shape[0]

        # Adaptive downsampling
        if total_samples > max_points:
            # Calculate downsampling factor
            downsample_factor = total_samples // max_points
            samples = samples[::downsample_factor]
            total_samples = samples.shape[0]

        # Generate time array
        time = np.arange(total_samples) / sample_rate

        # Convert to list of arrays per channel
        samples_list = [samples[:, i].tolist() for i in range(channels)]

        return {
            'time': time.tolist(),
            'samples': samples_list,
            'channels': channels,
            'sample_rate': sample_rate
        }

    def apply_lowpass_filter(
        self,
        file_id: str,
        cutoff_freq: float = 2000,
        filter_order: int = 4
    ) -> Dict:
        """
        Apply a Butterworth low-pass filter to the audio data.

        Args:
            file_id: Unique identifier for the uploaded file
            cutoff_freq: Cutoff frequency in Hz (default: 2000)
            filter_order: Filter order (default: 4)

        Returns:
            Dictionary containing filtered waveform data
        """
        # Load data if not already loaded
        if self._current_data is None or self._current_sample_rate is None:
            self.load_wav(file_id)

        samples = self._current_data
        sample_rate = self._current_sample_rate
        channels = samples.shape[1]
        total_samples = samples.shape[0]

        # Design Butterworth low-pass filter
        nyquist = sample_rate / 2
        normalized_cutoff = cutoff_freq / nyquist
        b, a = signal.butter(filter_order, normalized_cutoff, btype='low', analog=False)

        # Apply filter to each channel
        filtered_samples = np.zeros_like(samples)
        for i in range(channels):
            filtered_samples[:, i] = signal.filtfilt(b, a, samples[:, i])

        # Adaptive downsampling for visualization
        max_points = 10000
        if total_samples > max_points:
            downsample_factor = total_samples // max_points
            filtered_samples = filtered_samples[::downsample_factor]
            total_samples = filtered_samples.shape[0]

        # Generate time array
        time = np.arange(total_samples) / sample_rate

        # Convert to list of arrays per channel
        samples_list = [filtered_samples[:, i].tolist() for i in range(channels)]

        logger.info(f"Applied low-pass filter: {cutoff_freq}Hz cutoff")

        return {
            'time': time.tolist(),
            'samples': samples_list,
            'channels': channels,
            'sample_rate': sample_rate
        }

    def detect_changes(
        self,
        file_id: str,
        threshold_percent: float = 10.0
    ) -> Dict:
        """
        Detect high-change regions in the audio using first derivative.

        Args:
            file_id: Unique identifier for the uploaded file
            threshold_percent: Percentage of highest changes to highlight (default: 10)

        Returns:
            Dictionary containing:
                - regions: List of (start_time, end_time) tuples for high-change regions
                - threshold_percent: The threshold used
        """
        # Load data if not already loaded
        if self._current_data is None or self._current_sample_rate is None:
            self.load_wav(file_id)

        samples = self._current_data
        sample_rate = self._current_sample_rate
        channels = samples.shape[1]

        # Calculate change rate (absolute first derivative) for each channel
        change_rates = []
        for i in range(channels):
            channel_data = samples[:, i]
            diff = np.abs(np.diff(channel_data))
            change_rates.append(diff)

        # Combine channels (take max change across all channels)
        combined_change = np.maximum.reduce(change_rates)

        # Find threshold for top X%
        threshold = np.percentile(combined_change, 100 - threshold_percent)

        # Find high-change samples
        high_change_mask = combined_change > threshold

        # Group adjacent samples into regions
        regions = []
        in_region = False
        region_start = 0

        for i, is_high_change in enumerate(high_change_mask):
            if is_high_change and not in_region:
                region_start = i
                in_region = True
            elif not is_high_change and in_region:
                region_end = i
                start_time = region_start / sample_rate
                end_time = region_end / sample_rate
                regions.append({'start_time': start_time, 'end_time': end_time})
                in_region = False

        # Handle case where we end while still in a region
        if in_region:
            end_time = len(high_change_mask) / sample_rate
            start_time = region_start / sample_rate
            regions.append({'start_time': start_time, 'end_time': end_time})

        logger.info(f"Detected {len(regions)} high-change regions (top {threshold_percent}%)")

        return {
            'regions': regions,
            'threshold_percent': threshold_percent
        }

    def compute_spectrum(
        self,
        file_id: str,
        band_interval: int = 100
    ) -> Dict:
        """
        Compute the frequency spectrum using DFT/FFT.

        Args:
            file_id: Unique identifier for the uploaded file
            band_interval: Frequency band interval in Hz (default: 100)

        Returns:
            Dictionary containing:
                - frequencies: Array of frequency band centers
                - magnitudes: Array of magnitude values in dB
                - bands: Detailed 100Hz band data
        """
        # Load data if not already loaded
        if self._current_data is None or self._current_sample_rate is None:
            self.load_wav(file_id)

        samples = self._current_data
        sample_rate = self._current_sample_rate
        channels = samples.shape[1]

        # Mix channels if stereo
        if channels == 2:
            audio_data = np.mean(samples, axis=1)
        else:
            audio_data = samples[:, 0]

        # Apply Hamming window to reduce spectral leakage
        window = np.hamming(len(audio_data))
        windowed_data = audio_data * window

        # Compute FFT
        fft_result = np.fft.rfft(windowed_data)
        fft_freq = np.fft.rfftfreq(len(audio_data), 1/sample_rate)

        # Convert to magnitude (dB)
        magnitude = np.abs(fft_result)
        magnitude_db = 20 * np.log10(magnitude + 1e-10)  # Add small value to avoid log(0)

        # Aggregate into 100Hz bands
        nyquist = sample_rate / 2
        band_edges = np.arange(0, nyquist + band_interval, band_interval)

        band_frequencies = []
        band_magnitudes = []

        for i in range(len(band_edges) - 1):
            low = band_edges[i]
            high = band_edges[i + 1]

            # Find frequencies in this band
            mask = (fft_freq >= low) & (fft_freq < high)

            if np.any(mask):
                # Use average magnitude in dB for this band
                avg_magnitude = np.mean(magnitude_db[mask])
                band_frequencies.append(low + band_interval / 2)  # Center frequency
                band_magnitudes.append(avg_magnitude)

        logger.info(f"Computed spectrum: {len(band_frequencies)} frequency bands")

        return {
            'frequencies': band_frequencies,
            'magnitudes': band_magnitudes,
            'bands': [
                {'frequency': f, 'magnitude': m}
                for f, m in zip(band_frequencies, band_magnitudes)
            ]
        }

    def cleanup(self, file_id: str):
        """
        Remove uploaded file and clear cached data.

        Args:
            file_id: Unique identifier for the file to remove
        """
        file_path = self.upload_folder / f"{file_id}.wav"

        if file_path.exists():
            file_path.unlink()
            logger.info(f"Cleaned up file: {file_id}")

        # Clear cached data if it's for this file
        self._current_data = None
        self._current_sample_rate = None
