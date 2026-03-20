# WAV Audio Analyzer

A web-based audio analysis tool for visualizing WAV file waveforms, applying filters, detecting changes, and performing spectrum analysis.

## Features

- **WAV File Upload**: Upload and parse WAV audio files (up to 50MB)
- **Waveform Visualization**: Interactive waveform display with zoom and pan
- **Audio Filtering**: Apply low-pass Butterworth filter with configurable cutoff frequency
- **Change Detection**: Identify and highlight high-change regions in the audio
- **Spectrum Analysis**: DFT-based frequency spectrum with 100Hz band output
- **Data Export**: Export spectrum data as CSV

## Tech Stack

- **Backend**: Flask (Python)
- **Audio Processing**: NumPy, SciPy, SoundFile
- **Frontend**: Bootstrap 5, Plotly.js
- **Architecture**: Browser/Server (B/S)

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Setup

1. Clone the repository:
```bash
cd /path/to/001openspec
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. (Optional) Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your settings
```

5. Run the application:
```bash
python app.py
```

6. Open your browser and navigate to:
```
http://localhost:5000
```

## Usage

### Analyzing Audio Files

1. **Upload**: Drag and drop a WAV file or click to browse
2. **View Waveform**: The waveform is automatically displayed
3. **Apply Filter**: Set cutoff frequency (default: 2000Hz) and click "Apply Filter"
4. **Detect Changes**: Set threshold percentage (default: 10%) and click "Detect Changes"
5. **Analyze Spectrum**: Click "Analyze Spectrum" to view frequency analysis
6. **Export Data**: Click "Export Spectrum Data" to download CSV

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main page |
| `/api/upload` | POST | Upload WAV file |
| `/api/waveform/<file_id>` | GET | Get waveform data |
| `/api/filter/<file_id>?cutoff=<hz>` | POST | Apply low-pass filter |
| `/api/changes/<file_id>?threshold=<%>` | GET | Detect high changes |
| `/api/spectrum/<file_id>` | GET | Get frequency spectrum |
| `/api/export/<file_id>` | GET | Export spectrum as CSV |

## Project Structure

```
.
├── app.py                  # Flask application
├── requirements.txt        # Python dependencies
├── templates/
│   └── index.html         # Main web interface
├── services/
│   └── audio_processor.py # Audio processing service
├── uploads/               # Temporary file storage
└── openspec/             # OpenSpec workflow files
```

## Configuration

Configuration options in `app.py`:

- `MAX_CONTENT_LENGTH`: Maximum file upload size (default: 50MB)
- `UPLOAD_FOLDER`: Directory for uploaded files
- `SECRET_KEY`: Flask secret key

## Development

### Running in Development Mode

```bash
python app.py
```

The application runs with debug mode enabled by default.

### Adding Features

The codebase follows PEP 8 style guidelines. Key files:

- `app.py`: API endpoints and request handling
- `services/audio_processor.py`: Audio processing algorithms
- `templates/index.html`: Frontend interface and JavaScript

## License

MIT License

## Contributing

Contributions are welcome! Please follow PEP 8 style guidelines and add appropriate tests.
