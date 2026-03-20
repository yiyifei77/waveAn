"""
WAV Audio Analyzer - Flask Web Application

A web-based audio analysis tool for visualizing WAV file waveforms,
applying filters, detecting changes, and performing spectrum analysis.
"""

import os
import logging
import uuid
import csv
from io import StringIO
from pathlib import Path
from flask import Flask, render_template, jsonify, request, send_file, make_response
from werkzeug.utils import secure_filename

# Import AudioProcessor service
import sys
sys.path.append(str(Path(__file__).parent))
from services.audio_processor import AudioProcessor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
app.config['UPLOAD_FOLDER'] = Path('uploads')
app.config['ALLOWED_EXTENSIONS'] = {'wav'}
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# Ensure upload folder exists
app.config['UPLOAD_FOLDER'].mkdir(exist_ok=True)

# Initialize AudioProcessor
audio_processor = AudioProcessor(app.config['UPLOAD_FOLDER'])


def allowed_file(filename):
    """Check if file has allowed extension."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


# ============================================================================
# Main Routes
# ============================================================================

@app.route('/')
def index():
    """Main page - audio analyzer interface."""
    return render_template('index.html')


@app.route('/health')
def health():
    """Health check endpoint."""
    return jsonify({'status': 'healthy', 'service': 'wav-audio-analyzer'})


# ============================================================================
# API Endpoints
# ============================================================================

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """
    Upload and process a WAV file.

    Request:
        multipart/form-data with 'file' field containing the WAV file

    Response:
        JSON with file_id and metadata
    """
    # Check if file is present
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']

    # Check if filename is empty
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    # Validate file type
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Please upload a WAV file.'}), 400

    try:
        # Generate unique file ID
        file_id = str(uuid.uuid4())

        # Save file
        filename = secure_filename(file.filename)
        file_path = app.config['UPLOAD_FOLDER'] / f"{file_id}.wav"
        file.save(str(file_path))

        logger.info(f"File uploaded: {file_id} (original: {filename})")

        # Load and extract metadata
        metadata = audio_processor.load_wav(file_id)

        # Add filename to metadata
        metadata['filename'] = filename

        return jsonify({
            'file_id': file_id,
            'metadata': {
                'filename': filename,
                'sample_rate': metadata['sample_rate'],
                'channels': metadata['channels'],
                'duration': metadata['duration'],
                'bit_depth': metadata['bit_depth']
            }
        })

    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        return jsonify({'error': f'Failed to process file: {str(e)}'}), 500


@app.route('/api/waveform/<file_id>', methods=['GET'])
def get_waveform(file_id):
    """
    Get waveform data for visualization.

    Response:
        JSON with time array and samples
    """
    try:
        data = audio_processor.get_waveform_data(file_id)
        return jsonify(data)

    except FileNotFoundError:
        return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        logger.error(f"Error getting waveform: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/filter/<file_id>', methods=['POST'])
def apply_filter(file_id):
    """
    Apply low-pass filter to audio.

    Query params:
        cutoff: Cutoff frequency in Hz (default: 2000)

    Response:
        JSON with filtered waveform data
    """
    try:
        # Get cutoff frequency from query params
        cutoff = request.args.get('cutoff', 2000, type=float)

        # Validate cutoff frequency
        if cutoff < 100 or cutoff > 20000:
            return jsonify({'error': 'Cutoff frequency must be between 100 and 20000 Hz'}), 400

        data = audio_processor.apply_lowpass_filter(file_id, cutoff_freq=cutoff)
        return jsonify(data)

    except FileNotFoundError:
        return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        logger.error(f"Error applying filter: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/changes/<file_id>', methods=['GET'])
def detect_changes(file_id):
    """
    Detect high-change regions in audio.

    Query params:
        threshold: Percentage threshold (default: 10)

    Response:
        JSON with list of regions (start_time, end_time)
    """
    try:
        # Get threshold from query params
        threshold = request.args.get('threshold', 10, type=float)

        # Validate threshold
        if threshold < 1 or threshold > 50:
            return jsonify({'error': 'Threshold must be between 1 and 50'}), 400

        data = audio_processor.detect_changes(file_id, threshold_percent=threshold)
        return jsonify(data)

    except FileNotFoundError:
        return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        logger.error(f"Error detecting changes: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/spectrum/<file_id>', methods=['GET'])
def get_spectrum(file_id):
    """
    Compute and return frequency spectrum.

    Response:
        JSON with frequencies and magnitudes
    """
    try:
        data = audio_processor.compute_spectrum(file_id)
        return jsonify(data)

    except FileNotFoundError:
        return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        logger.error(f"Error computing spectrum: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/export/<file_id>', methods=['GET'])
def export_spectrum(file_id):
    """
    Export spectrum data as CSV file.

    Response:
        CSV file download
    """
    try:
        # Get spectrum data
        data = audio_processor.compute_spectrum(file_id)

        # Create CSV
        output = StringIO()
        writer = csv.writer(output)

        # Write header
        writer.writerow(['Frequency_Band_Hz', 'Magnitude_dB'])

        # Write data
        for freq, mag in zip(data['frequencies'], data['magnitudes']):
            writer.writerow([freq, f"{mag:.2f}"])

        # Create response
        output.seek(0)
        response = make_response(output.getvalue())
        response.headers['Content-Type'] = 'text/csv'
        response.headers['Content-Disposition'] = f'attachment; filename=spectrum_{file_id}.csv'

        return response

    except FileNotFoundError:
        return jsonify({'error': 'File not found'}), 404
    except Exception as e:
        logger.error(f"Error exporting spectrum: {e}")
        return jsonify({'error': str(e)}), 500


# ============================================================================
# Error Handlers
# ============================================================================

@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large error."""
    return jsonify({'error': 'File too large. Maximum size is 50MB.'}), 413


@app.errorhandler(404)
def not_found(error):
    """Handle 404 error."""
    return jsonify({'error': 'Resource not found'}), 404


@app.errorhandler(500)
def internal_server_error(error):
    """Handle internal server error."""
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error occurred.'}), 500


if __name__ == '__main__':
    import argparse

    # Parse command line arguments
    parser = argparse.ArgumentParser(description='WAV Audio Analyzer')
    parser.add_argument('--port', type=int, default=5002, help='Port to run the server on')
    args = parser.parse_args()

    app.run(debug=True, host='0.0.0.0', port=args.port)
