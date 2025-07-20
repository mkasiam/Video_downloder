# Social Media Video Downloader

A Python GUI application that allows you to download videos from YouTube, Facebook, and Instagram with an easy-to-use interface.

## Features

- **Multi-Platform Support**: Download videos from YouTube, Facebook, and Instagram
- **User-Friendly GUI**: Built with tkinter for a simple and intuitive interface
- **Quality Selection**: Choose from different video qualities (best, 720p, 480p, 360p, worst)
- **Auto-Detection**: Automatically detects the platform from the URL
- **Download Progress**: Real-time progress tracking with download speed
- **Organized Downloads**: Saves videos to a dedicated folder with proper naming
- **Cross-Platform**: Works on Windows, macOS, and Linux

## Screenshots

The application features a clean interface with:
- URL input field with paste functionality
- Platform selection (auto-detect or manual)
- Quality selection dropdown
- Directory selection for downloads
- Progress bar and status updates
- Download log for tracking operations

## Installation

1. **Clone or download this project**
2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. **Run the application**:
   ```bash
   python main.py
   ```

2. **Download a video**:
   - Paste or enter a video URL from YouTube, Facebook, or Instagram
   - Select your preferred quality
   - Choose download location (optional)
   - Click "Download Video"

3. **Monitor progress**:
   - Watch the progress bar and status updates
   - Check the log for detailed information
   - Open the download folder when complete

## Supported Platforms

- **YouTube**: All video types including playlists and live streams
- **Facebook**: Public videos and posts
- **Instagram**: Posts, stories, and IGTV videos

## Requirements

- Python 3.7 or higher
- tkinter (usually included with Python)
- yt-dlp library
- Internet connection

## Dependencies

The application uses the following Python packages:
- `yt-dlp`: For video downloading functionality
- `tkinter`: For the GUI interface (built-in with Python)
- `requests`: For HTTP requests
- `pathlib`: For file path handling (built-in with Python)

## File Structure

```
video downloder/
├── main.py              # Main application file
├── requirements.txt     # Python dependencies
├── README.md           # This file
└── .github/
    └── copilot-instructions.md  # Copilot instructions
```

## Troubleshooting

### Common Issues

1. **"yt-dlp not installed" error**:
   ```bash
   pip install yt-dlp
   ```

2. **Permission denied when downloading**:
   - Make sure you have write permissions to the download directory
   - Try selecting a different download folder

3. **Download fails for certain videos**:
   - Some videos may be region-locked or private
   - Try a different quality setting
   - Check if the URL is correct and accessible

4. **GUI doesn't appear on Linux**:
   ```bash
   sudo apt-get install python3-tk
   ```

### Platform-Specific Notes

- **macOS**: Application should work out of the box
- **Windows**: Make sure Python is added to PATH
- **Linux**: May need to install tkinter separately

## Legal Notice

This tool is for educational purposes and personal use only. Please respect copyright laws and the terms of service of the platforms you're downloading from. Only download videos that you have permission to download.

## Features in Detail

### URL Input
- Supports direct paste from clipboard
- Auto-detects platform from URL format
- Validates URL before processing

### Quality Options
- **Best**: Highest available quality (up to 1080p)
- **720p**: HD quality
- **480p**: Standard quality
- **360p**: Lower quality for smaller file sizes
- **Worst**: Lowest available quality

### Download Management
- Creates organized folder structure
- Prevents filename conflicts
- Shows download progress and speed
- Logs all operations for debugging

## Contributing

Feel free to contribute to this project by:
- Reporting bugs
- Suggesting new features
- Improving the code
- Adding support for more platforms

## License

This project is open source and available under the MIT License.
