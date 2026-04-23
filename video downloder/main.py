#!/usr/bin/env python3
"""
Social Media Video Downloader - Enhanced Version
A comprehensive GUI application to download videos from YouTube, Facebook, Instagram, and more
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import os
import sys
import shutil
from pathlib import Path
import json
import webbrowser
import subprocess
from datetime import datetime
from typing import Dict, List, Optional, Any
import re

try:
    import yt_dlp
    import requests
except ImportError:
    print("Required packages not installed. Please install them using:")
    print("pip install yt-dlp requests")
    sys.exit(1)

class Config:
    """Configuration manager for the application"""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = str(Path.home() / ".video_downloader_config.json")
        self.config_path = config_path
        self.default_config = {
            "download_directory": str(Path.home() / "Downloads" / "VideoDownloader"),
            "default_quality": "best",
            "default_platform": "auto",
            "max_concurrent_downloads": 3,
            "audio_only": False,
            "subtitle_download": False,
            "theme": "default",
            "auto_open_folder": True,
            "download_history": []
        }
        self.config = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        try:
            if Path(self.config_path).exists():
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                # Merge with defaults for any missing keys
                for key, value in self.default_config.items():
                    if key not in config:
                        config[key] = value
                return config
        except Exception as e:
            print(f"Error loading config: {e}")
        return self.default_config.copy()
    
    def save_config(self) -> None:
        """Save configuration to file"""
        try:
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def get(self, key: str, default=None):
        """Get configuration value"""
        return self.config.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Set configuration value"""
        self.config[key] = value
        self.save_config()

class DownloadHistory:
    """Manages download history"""
    
    def __init__(self, config: Config):
        self.config = config
    
    def add_download(self, url: str, title: str, status: str, file_path: str = "") -> None:
        """Add download to history"""
        history = self.config.get("download_history", [])
        entry = {
            "url": url,
            "title": title,
            "status": status,
            "file_path": file_path,
            "timestamp": datetime.now().isoformat(),
            "platform": self._detect_platform(url)
        }
        history.insert(0, entry)  # Add to beginning
        # Keep only last 100 downloads
        if len(history) > 100:
            history = history[:100]
        self.config.set("download_history", history)
    
    def get_history(self) -> List[Dict[str, Any]]:
        """Get download history"""
        return self.config.get("download_history", [])
    
    def clear_history(self) -> None:
        """Clear download history"""
        self.config.set("download_history", [])
    
    def _detect_platform(self, url: str) -> str:
        """Detect platform from URL"""
        if "youtube.com" in url or "youtu.be" in url:
            return "YouTube"
        elif "facebook.com" in url or "fb.watch" in url:
            return "Facebook"
        elif "instagram.com" in url:
            return "Instagram"
        elif "tiktok.com" in url:
            return "TikTok"
        elif "twitter.com" in url or "x.com" in url:
            return "Twitter/X"
        elif "vimeo.com" in url:
            return "Vimeo"
        return "Unknown"

class VideoDownloader:
    """Enhanced Video Downloader with advanced features"""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Advanced Social Media Video Downloader v2.0")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # Initialize configuration and history
        self.config = Config()
        self.history = DownloadHistory(self.config)
        
        # Download directory
        self.download_dir = self.config.get("download_directory")
        Path(self.download_dir).mkdir(parents=True, exist_ok=True)
        
        # Download queue and management
        self.download_queue: List[Dict[str, Any]] = []
        self.active_downloads: Dict[str, threading.Thread] = {}
        self.max_concurrent = self.config.get("max_concurrent_downloads", 3)
        
        # Setup UI
        self.setup_styles()
        self.setup_menu()
        self.setup_ui()
        
        # Load saved settings
        self.load_settings()
        
        # Center window
        self.center_window()
    
    def setup_styles(self) -> None:
        """Setup custom styles for the application"""
        style = ttk.Style()
        
        # Configure styles
        style.configure("Title.TLabel", font=("Arial", 18, "bold"))
        style.configure("Heading.TLabel", font=("Arial", 12, "bold"))
        style.configure("Success.TLabel", foreground="green")
        style.configure("Error.TLabel", foreground="red")
        style.configure("Download.TButton", font=("Arial", 11, "bold"))
    
    def setup_menu(self) -> None:
        """Setup application menu bar"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Clear Downloads", command=self.clear_all_downloads)
        file_menu.add_command(label="Open Download Folder", command=self.open_download_folder)
        file_menu.add_separator()
        file_menu.add_command(label="Export History", command=self.export_history)
        file_menu.add_command(label="Import URLs", command=self.import_urls)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Settings", command=self.show_settings)
        tools_menu.add_command(label="Download History", command=self.show_history)
        tools_menu.add_command(label="Update yt-dlp", command=self.update_ytdlp)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="Supported Sites", command=self.show_supported_sites)
        help_menu.add_command(label="Keyboard Shortcuts", command=self.show_shortcuts)
        help_menu.add_separator()
        help_menu.add_command(label="About", command=self.show_about)
    
    def setup_ui(self) -> None:
        """Setup the main user interface"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Main download tab
        self.main_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.main_frame, text="Download")
        self.setup_main_tab()
        
        # Queue tab
        self.queue_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.queue_frame, text="Queue")
        self.setup_queue_tab()
        
        # History tab
        self.history_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.history_frame, text="History")
        self.setup_history_tab()
    
    def setup_main_tab(self) -> None:
        """Setup the main download tab"""
        main_frame = ttk.Frame(self.main_frame, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Advanced Video Downloader", 
                               style="Title.TLabel")
        title_label.pack(pady=(0, 20))
        
        # URL input section
        url_frame = ttk.LabelFrame(main_frame, text="Video URL", padding="10")
        url_frame.pack(fill=tk.X, pady=(0, 10))
        
        url_input_frame = ttk.Frame(url_frame)
        url_input_frame.pack(fill=tk.X)
        url_input_frame.columnconfigure(1, weight=1)
        
        ttk.Label(url_input_frame, text="URL:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        self.url_var = tk.StringVar()
        self.url_entry = ttk.Entry(url_input_frame, textvariable=self.url_var, font=("Arial", 10))
        self.url_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        self.url_entry.bind('<Control-v>', self.on_paste)
        self.url_entry.bind('<Return>', self.on_enter_pressed)
        
        # URL buttons
        url_btn_frame = ttk.Frame(url_input_frame)
        url_btn_frame.grid(row=0, column=2)
        
        ttk.Button(url_btn_frame, text="Paste", command=self.paste_url).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(url_btn_frame, text="Clear", command=self.clear_url).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(url_btn_frame, text="Preview", command=self.preview_video).pack(side=tk.LEFT)
        
        # Options section
        options_frame = ttk.LabelFrame(main_frame, text="Download Options", padding="10")
        options_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Create three columns for options
        left_options = ttk.Frame(options_frame)
        left_options.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        middle_options = ttk.Frame(options_frame)
        middle_options.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=20)
        
        right_options = ttk.Frame(options_frame)
        right_options.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Platform selection (left)
        ttk.Label(left_options, text="Platform:", style="Heading.TLabel").pack(anchor=tk.W)
        self.platform_var = tk.StringVar(value=self.config.get("default_platform", "auto"))
        platforms = [("Auto Detect", "auto"), ("YouTube", "youtube"), ("Facebook", "facebook"), 
                    ("Instagram", "instagram"), ("TikTok", "tiktok"), ("Twitter/X", "twitter")]
        
        for text, value in platforms:
            ttk.Radiobutton(left_options, text=text, variable=self.platform_var, 
                           value=value).pack(anchor=tk.W)
        
        # Quality and format selection (middle)
        ttk.Label(middle_options, text="Quality:", style="Heading.TLabel").pack(anchor=tk.W)
        self.quality_var = tk.StringVar(value=self.config.get("default_quality", "best"))
        quality_combo = ttk.Combobox(middle_options, textvariable=self.quality_var, 
                                   values=["best", "1080p", "720p", "480p", "360p", "240p", "worst"], 
                                   state="readonly", width=15)
        quality_combo.pack(anchor=tk.W, pady=(5, 10))

        quality_hint_frame = ttk.Frame(middle_options)
        quality_hint_frame.pack(anchor=tk.W, fill=tk.X, pady=(0, 10))
        ttk.Button(quality_hint_frame, text="Check Qualities",
              command=self.fetch_available_qualities).pack(anchor=tk.W)
        self.available_qualities_var = tk.StringVar(value="Available: not checked")
        ttk.Label(quality_hint_frame, textvariable=self.available_qualities_var,
             foreground="#555").pack(anchor=tk.W, pady=(4, 0))
        
        ttk.Label(middle_options, text="Format:", style="Heading.TLabel").pack(anchor=tk.W)
        self.format_var = tk.StringVar(value="video")
        ttk.Radiobutton(middle_options, text="Video + Audio", variable=self.format_var, 
                       value="video").pack(anchor=tk.W)
        ttk.Radiobutton(middle_options, text="Audio Only (MP3)", variable=self.format_var, 
                       value="audio").pack(anchor=tk.W)
        
        # Additional options (right)
        ttk.Label(right_options, text="Extra Options:", style="Heading.TLabel").pack(anchor=tk.W)
        
        self.subtitle_var = tk.BooleanVar(value=self.config.get("subtitle_download", False))
        ttk.Checkbutton(right_options, text="Download Subtitles", 
                       variable=self.subtitle_var).pack(anchor=tk.W)
        
        self.playlist_var = tk.BooleanVar()
        ttk.Checkbutton(right_options, text="Download Playlist", 
                       variable=self.playlist_var).pack(anchor=tk.W)
        
        self.thumbnail_var = tk.BooleanVar()
        ttk.Checkbutton(right_options, text="Download Thumbnail", 
                       variable=self.thumbnail_var).pack(anchor=tk.W)
        
        # Download directory
        dir_frame = ttk.LabelFrame(main_frame, text="Download Location", padding="10")
        dir_frame.pack(fill=tk.X, pady=(0, 10))
        
        dir_input_frame = ttk.Frame(dir_frame)
        dir_input_frame.pack(fill=tk.X)
        dir_input_frame.columnconfigure(0, weight=1)
        
        self.dir_var = tk.StringVar(value=self.download_dir)
        dir_entry = ttk.Entry(dir_input_frame, textvariable=self.dir_var, state="readonly")
        dir_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Button(dir_input_frame, text="Browse", command=self.browse_directory).grid(row=0, column=1)
        
        # Action buttons
        action_frame = ttk.Frame(main_frame)
        action_frame.pack(fill=tk.X, pady=10)
        
        # Main download button
        self.download_btn = ttk.Button(action_frame, text="Download Now", 
                                     command=self.start_download, style="Download.TButton")
        self.download_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Queue button
        ttk.Button(action_frame, text="Add to Queue", 
                  command=self.add_to_queue).pack(side=tk.LEFT, padx=(0, 10))
        
        # Process queue button
        self.process_queue_btn = ttk.Button(action_frame, text="Process Queue", 
                                          command=self.process_queue)
        self.process_queue_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        # Stop all button
        self.stop_all_btn = ttk.Button(action_frame, text="Stop All", 
                                     command=self.stop_all_downloads, state="disabled")
        self.stop_all_btn.pack(side=tk.LEFT)
        
        # Progress section
        progress_frame = ttk.LabelFrame(main_frame, text="Progress", padding="10")
        progress_frame.pack(fill=tk.BOTH, expand=True)
        
        # Overall progress
        ttk.Label(progress_frame, text="Overall Progress:").pack(anchor=tk.W)
        self.overall_progress = ttk.Progressbar(progress_frame, mode='determinate')
        self.overall_progress.pack(fill=tk.X, pady=(5, 10))
        
        # Current download progress
        ttk.Label(progress_frame, text="Current Download:").pack(anchor=tk.W)
        self.current_progress = ttk.Progressbar(progress_frame, mode='indeterminate')
        self.current_progress.pack(fill=tk.X, pady=(5, 10))
        
        # Status
        self.status_var = tk.StringVar(value="Ready to download")
        status_label = ttk.Label(progress_frame, textvariable=self.status_var)
        status_label.pack(anchor=tk.W, pady=(0, 10))
        
        # Log output
        ttk.Label(progress_frame, text="Download Log:").pack(anchor=tk.W)
        log_frame = ttk.Frame(progress_frame)
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # Log controls
        log_controls = ttk.Frame(progress_frame)
        log_controls.pack(fill=tk.X, pady=(5, 0))
        
        ttk.Button(log_controls, text="Clear Log", command=self.clear_log).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(log_controls, text="Save Log", command=self.save_log).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(log_controls, text="Open Download Folder", 
                  command=self.open_download_folder).pack(side=tk.LEFT)
    
    def setup_queue_tab(self) -> None:
        """Setup the download queue tab"""
        queue_frame = ttk.Frame(self.queue_frame, padding="10")
        queue_frame.pack(fill=tk.BOTH, expand=True)
        
        # Queue controls
        controls_frame = ttk.Frame(queue_frame)
        controls_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(controls_frame, text="Process Queue", 
                  command=self.process_queue).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="Clear Queue", 
                  command=self.clear_queue).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="Remove Selected", 
                  command=self.remove_selected_from_queue).pack(side=tk.LEFT)
        
        # Queue list
        ttk.Label(queue_frame, text="Download Queue:", style="Heading.TLabel").pack(anchor=tk.W)
        
        # Create treeview for queue
        columns = ("URL", "Platform", "Quality", "Status")
        self.queue_tree = ttk.Treeview(queue_frame, columns=columns, show="headings", height=15)
        
        # Configure columns
        self.queue_tree.heading("URL", text="URL")
        self.queue_tree.heading("Platform", text="Platform")
        self.queue_tree.heading("Quality", text="Quality")
        self.queue_tree.heading("Status", text="Status")
        
        self.queue_tree.column("URL", width=400)
        self.queue_tree.column("Platform", width=100)
        self.queue_tree.column("Quality", width=80)
        self.queue_tree.column("Status", width=100)
        
        # Add scrollbar
        queue_scrollbar = ttk.Scrollbar(queue_frame, orient=tk.VERTICAL, command=self.queue_tree.yview)
        self.queue_tree.configure(yscrollcommand=queue_scrollbar.set)
        
        self.queue_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        queue_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def setup_history_tab(self) -> None:
        """Setup the download history tab"""
        history_frame = ttk.Frame(self.history_frame, padding="10")
        history_frame.pack(fill=tk.BOTH, expand=True)
        
        # History controls
        controls_frame = ttk.Frame(history_frame)
        controls_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(controls_frame, text="Refresh", 
                  command=self.refresh_history).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="Clear History", 
                  command=self.clear_history).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(controls_frame, text="Export History", 
                  command=self.export_history).pack(side=tk.LEFT)
        
        # History list
        ttk.Label(history_frame, text="Download History:", style="Heading.TLabel").pack(anchor=tk.W)
        
        # Create treeview for history
        columns = ("Date", "Title", "Platform", "Status", "File")
        self.history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=20)
        
        # Configure columns
        self.history_tree.heading("Date", text="Date")
        self.history_tree.heading("Title", text="Title")
        self.history_tree.heading("Platform", text="Platform")
        self.history_tree.heading("Status", text="Status")
        self.history_tree.heading("File", text="File Path")
        
        self.history_tree.column("Date", width=150)
        self.history_tree.column("Title", width=300)
        self.history_tree.column("Platform", width=100)
        self.history_tree.column("Status", width=100)
        self.history_tree.column("File", width=300)
        
        # Add scrollbar
        history_scrollbar = ttk.Scrollbar(history_frame, orient=tk.VERTICAL, command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=history_scrollbar.set)
        
        self.history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        history_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Populate history
        self.refresh_history()
    
    # Event handlers and utility methods
    def on_paste(self, event) -> None:
        """Handle paste event"""
        self.root.after(1, self.paste_url)
    
    def on_enter_pressed(self, event) -> None:
        """Handle enter key press"""
        self.start_download()
    
    def paste_url(self) -> None:
        """Paste URL from clipboard"""
        try:
            url = self.root.clipboard_get()
            self.url_var.set(url)
            self.log(f"✓ Pasted URL: {url[:50]}{'...' if len(url) > 50 else ''}")
        except tk.TclError:
            messagebox.showwarning("Warning", "No text in clipboard")
    
    def clear_url(self) -> None:
        """Clear URL input"""
        self.url_var.set("")
    
    def preview_video(self) -> None:
        """Preview video information"""
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Error", "Please enter a video URL")
            return

        self.fetch_available_qualities()
        
        def get_info():
            try:
                self.log("🔍 Getting video information...")
                ydl_opts = {'quiet': True}
                
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                    
                    preview_text = f"""
Title: {info.get('title', 'N/A')}
Duration: {self._format_duration(info.get('duration', 0))}
Uploader: {info.get('uploader', 'N/A')}
Upload Date: {info.get('upload_date', 'N/A')}
View Count: {info.get('view_count', 'N/A'):,} views
Description: {info.get('description', 'N/A')[:200]}...
"""
                    
                    self.root.after(0, lambda: messagebox.showinfo("Video Preview", preview_text))
                    self.log("✓ Video information retrieved")
                    
            except Exception as e:
                error_msg = f"Failed to get video info: {str(e)}"
                self.root.after(0, lambda: messagebox.showerror("Error", error_msg))
                self.log(f"✗ {error_msg}")
        
        threading.Thread(target=get_info, daemon=True).start()

    def fetch_available_qualities(self) -> None:
        """Fetch and display exact available video qualities for the current URL."""
        url = self.url_var.get().strip()
        if not url:
            self.available_qualities_var.set("Available: enter URL first")
            return

        self.available_qualities_var.set("Available: checking...")

        def worker() -> None:
            try:
                probe_opts = {
                    'quiet': True,
                    'skip_download': True,
                }
                with yt_dlp.YoutubeDL(probe_opts) as probe_ydl:
                    info = probe_ydl.extract_info(url, download=False)

                qualities = self._extract_available_qualities(info)
                if qualities:
                    text = f"Available: {', '.join(qualities)}"
                else:
                    text = "Available: unknown"

                self.root.after(0, lambda: self.available_qualities_var.set(text))
                self.log(f"📺 Available qualities: {', '.join(qualities) if qualities else 'unknown'}")
            except Exception as e:
                self.root.after(0, lambda: self.available_qualities_var.set("Available: check failed"))
                self.log(f"⚠️ Could not fetch qualities: {str(e)}")

        threading.Thread(target=worker, daemon=True).start()
    
    def browse_directory(self) -> None:
        """Browse for download directory"""
        directory = filedialog.askdirectory(initialdir=self.download_dir)
        if directory:
            self.dir_var.set(directory)
            self.download_dir = directory
            self.config.set("download_directory", directory)
    
    def add_to_queue(self) -> None:
        """Add current URL to download queue"""
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Error", "Please enter a video URL")
            return
        
        queue_item = {
            "url": url,
            "platform": self.platform_var.get(),
            "quality": self.quality_var.get(),
            "format": self.format_var.get(),
            "subtitle": self.subtitle_var.get(),
            "playlist": self.playlist_var.get(),
            "thumbnail": self.thumbnail_var.get(),
            "status": "Queued"
        }
        
        self.download_queue.append(queue_item)
        self.update_queue_display()
        self.log(f"➕ Added to queue: {url[:50]}{'...' if len(url) > 50 else ''}")
        
        # Clear URL after adding to queue
        self.clear_url()
    
    def update_queue_display(self) -> None:
        """Update the queue display"""
        # Clear existing items
        for item in self.queue_tree.get_children():
            self.queue_tree.delete(item)
        
        # Add queue items
        for i, item in enumerate(self.download_queue):
            self.queue_tree.insert("", tk.END, values=(
                item["url"][:50] + "..." if len(item["url"]) > 50 else item["url"],
                item["platform"],
                item["quality"],
                item["status"]
            ))
    
    def process_queue(self) -> None:
        """Process the download queue"""
        if not self.download_queue:
            messagebox.showinfo("Info", "Download queue is empty")
            return
        
        self.log(f"🚀 Processing queue with {len(self.download_queue)} items...")
        
        for item in self.download_queue:
            if item["status"] == "Queued":
                if len(self.active_downloads) < self.max_concurrent:
                    self._start_queue_download(item)
                else:
                    break  # Wait for current downloads to finish
    
    def _start_queue_download(self, item: Dict[str, Any]) -> None:
        """Start downloading a queued item"""
        item["status"] = "Downloading"
        self.update_queue_display()
        
        thread = threading.Thread(target=self._download_queue_item, args=(item,))
        thread.daemon = True
        self.active_downloads[item["url"]] = thread
        thread.start()
    
    def _download_queue_item(self, item: Dict[str, Any]) -> None:
        """Download a single queue item"""
        try:
            success = self._download_with_options(
                item["url"], 
                item["platform"], 
                item["quality"], 
                item["format"],
                item["subtitle"], 
                item["playlist"], 
                item["thumbnail"]
            )
            
            if success:
                item["status"] = "Completed"
                self.log(f"✓ Queue download completed: {item['url'][:50]}...")
            else:
                item["status"] = "Failed"
                self.log(f"✗ Queue download failed: {item['url'][:50]}...")
                
        except Exception as e:
            item["status"] = "Failed"
            self.log(f"✗ Queue download error: {str(e)}")
        
        finally:
            # Remove from active downloads
            if item["url"] in self.active_downloads:
                del self.active_downloads[item["url"]]
            
            # Update display
            self.root.after(0, self.update_queue_display)
            
            # Continue processing queue
            if item["status"] in ["Completed", "Failed"]:
                self.root.after(100, self.process_queue)
    
    def start_download(self) -> None:
        """Start immediate download"""
        url = self.url_var.get().strip()
        if not url:
            messagebox.showerror("Error", "Please enter a video URL")
            return
        
        # Disable download button
        self.download_btn.config(state="disabled")
        self.current_progress.start()
        self.status_var.set("Downloading...")
        
        # Start download in separate thread
        thread = threading.Thread(target=self._download_immediate, args=(url,))
        thread.daemon = True
        thread.start()
    
    def _download_immediate(self, url: str) -> None:
        """Perform immediate download"""
        try:
            success = self._download_with_options(
                url,
                self.platform_var.get(),
                self.quality_var.get(),
                self.format_var.get(),
                self.subtitle_var.get(),
                self.playlist_var.get(),
                self.thumbnail_var.get()
            )
            
            if success:
                self.root.after(0, lambda: self.status_var.set("Download completed successfully!"))
                if self.config.get("auto_open_folder", True):
                    self.root.after(1000, self.open_download_folder)
            else:
                self.root.after(0, lambda: self.status_var.set("Download failed"))
                
        except Exception as e:
            error_msg = f"Download failed: {str(e)}"
            self.root.after(0, lambda: self.status_var.set("Download failed"))
            self.root.after(0, lambda: messagebox.showerror("Download Error", error_msg))
        
        finally:
            # Re-enable download button
            self.root.after(0, lambda: self.download_btn.config(state="normal"))
            self.root.after(0, lambda: self.current_progress.stop())
    
    def _download_with_options(self, url: str, platform: str, quality: str, 
                             format_type: str, subtitles: bool, playlist: bool, 
                             thumbnail: bool) -> bool:
        """Download with specified options"""
        try:
            self.log(f"🎬 Starting download: {url[:50]}{'...' if len(url) > 50 else ''}")
            
            # Configure yt-dlp options
            ydl_opts = {
                'outtmpl': os.path.join(self.download_dir, '%(title)s.%(ext)s'),
                'progress_hooks': [self.progress_hook],
                'ignoreconfig': True,
                'overwrites': True,
                'remote_components': ['ejs:github'],
            }

            node_path = shutil.which("node")
            if node_path:
                ydl_opts['js_runtimes'] = {
                    'node': {'path': node_path}
                }
                self.log(f"🧩 JS runtime configured: node ({node_path})")
            else:
                self.log("⚠️ Node.js not found in PATH. Some YouTube formats may be unavailable.")
            
            # Additional options
            if subtitles:
                ydl_opts['writesubtitles'] = True
                ydl_opts['writeautomaticsub'] = True
            
            if thumbnail:
                ydl_opts['writethumbnail'] = True
            
            if not playlist:
                ydl_opts['noplaylist'] = True
            
            # Platform-specific options
            if platform != "auto":
                # Note: yt-dlp handles platform detection automatically
                pass

            # Probe metadata first so we can enforce exact quality selection.
            probe_opts = {
                'quiet': True,
                'noplaylist': not playlist,
                'skip_download': True,
                'ignoreconfig': True,
                'remote_components': ['ejs:github'],
            }
            if node_path:
                probe_opts['js_runtimes'] = {
                    'node': {'path': node_path}
                }
            with yt_dlp.YoutubeDL(probe_opts) as probe_ydl:
                info = probe_ydl.extract_info(url, download=False)

            # Set format based on quality and type
            if format_type == "audio":
                ydl_opts['format'] = 'bestaudio/best'
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            else:
                ffmpeg_path = shutil.which("ffmpeg")
                if not ffmpeg_path:
                    raise ValueError(
                        "ffmpeg is required for exact video quality downloads but was not found in PATH."
                    )

                ydl_opts['format'] = self._get_format_selector(quality, info)
                ydl_opts['prefer_ffmpeg'] = True
                ydl_opts['ffmpeg_location'] = ffmpeg_path
                ydl_opts['merge_output_format'] = 'mp4'
                self.log(f"🎯 Enforcing exact quality: {quality}")
                self.log(f"🛠️ Using ffmpeg: {ffmpeg_path}")

                target_height = self._quality_to_height(quality)
                if target_height is not None:
                    # Validate yt-dlp's resolved selection before actual download.
                    verify_opts = dict(ydl_opts)
                    verify_opts['quiet'] = True
                    verify_opts['skip_download'] = True
                    verify_opts.pop('progress_hooks', None)
                    with yt_dlp.YoutubeDL(verify_opts) as verify_ydl:
                        resolved_info = verify_ydl.extract_info(url, download=False)

                    selected_heights = self._extract_selected_heights(resolved_info)
                    self.log(f"🔎 Resolved format: {self._describe_selected_formats(resolved_info)}")
                    if target_height not in selected_heights:
                        raise ValueError(
                            f"Selected quality {quality} is not available for this video. "
                            f"Detected selected heights: {sorted(selected_heights) if selected_heights else 'unknown'}"
                        )
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                title = info.get('title', 'Unknown')
                
                self.log(f"📝 Title: {title}")
                self.log(f"⏱️ Duration: {self._format_duration(info.get('duration', 0))}")
                
                # Download the video
                downloaded_info = ydl.extract_info(url, download=True)

                target_height = self._quality_to_height(quality) if format_type == "video" else None
                if target_height is not None:
                    downloaded_heights = self._extract_selected_heights(downloaded_info)
                    self.log(f"📦 Downloaded format: {self._describe_selected_formats(downloaded_info)}")
                    if target_height not in downloaded_heights:
                        raise ValueError(
                            f"Downloaded video does not match requested quality {quality}. "
                            f"Actual heights: {sorted(downloaded_heights) if downloaded_heights else 'unknown'}"
                        )

                    saved_file = self._find_downloaded_file_path(downloaded_info)
                    if saved_file:
                        actual_file_height = self._probe_video_height(saved_file)
                        self.log(f"📐 Saved file resolution check: {saved_file} -> {actual_file_height or 'unknown'}p")
                        if actual_file_height is not None and actual_file_height != target_height:
                            raise ValueError(
                                f"Saved file resolution mismatch. Requested {quality}, got {actual_file_height}p."
                            )
                    else:
                        self.log("⚠️ Could not locate saved file for ffprobe validation")
                
                # Add to history
                self.history.add_download(url, title, "Completed", self.download_dir)
                
            self.log("✅ Download completed successfully!")
            return True
            
        except Exception as e:
            error_msg = f"Download failed: {str(e)}"
            self.log(f"❌ {error_msg}")
            self.history.add_download(url, "Unknown", "Failed", "")
            return False
    
    def _get_format_selector(self, quality: str, info: Dict[str, Any]) -> str:
        """Get yt-dlp format selector and enforce exact quality when requested."""
        if quality == "best":
            return "bestvideo+bestaudio/best"
        if quality == "worst":
            return "worstvideo+worstaudio/worst"

        if not quality.endswith("p"):
            return "bestvideo+bestaudio/best"

        try:
            target_height = int(quality[:-1])
        except ValueError:
            return "bestvideo+bestaudio/best"

        formats = info.get("formats", []) if isinstance(info, dict) else []
        has_exact_height = any(
            isinstance(fmt, dict)
            and fmt.get("height") == target_height
            and fmt.get("vcodec") not in (None, "none")
            for fmt in formats
        )

        if not has_exact_height:
            raise ValueError(
                f"Selected quality {quality} is not available for this video. "
                "Please choose another quality."
            )

        # Exact-height only selector. No lower/higher quality fallback.
        return (
            f"bestvideo[height={target_height}]+bestaudio/"
            f"best[height={target_height}][vcodec!=none][acodec!=none]"
        )

    def _quality_to_height(self, quality: str) -> Optional[int]:
        """Convert quality string like '720p' to integer height."""
        if not quality or not quality.endswith("p"):
            return None
        try:
            return int(quality[:-1])
        except ValueError:
            return None

    def _extract_available_qualities(self, info: Dict[str, Any]) -> List[str]:
        """Extract unique, sorted quality labels from yt-dlp formats."""
        formats = info.get("formats", []) if isinstance(info, dict) else []
        heights = {
            fmt.get("height") for fmt in formats
            if isinstance(fmt, dict)
            and fmt.get("height")
            and fmt.get("vcodec") not in (None, "none")
        }
        return [f"{h}p" for h in sorted(heights, reverse=True)]

    def _extract_selected_heights(self, info: Dict[str, Any]) -> set:
        """Get heights from resolved selected format(s)."""
        heights = set()
        if not isinstance(info, dict):
            return heights

        selected_list = info.get("requested_formats") or []
        if not selected_list and info.get("height"):
            selected_list = [info]

        for fmt in selected_list:
            if isinstance(fmt, dict):
                h = fmt.get("height")
                if isinstance(h, int):
                    heights.add(h)
        return heights

    def _describe_selected_formats(self, info: Dict[str, Any]) -> str:
        """Build a short debug description of selected format id/height/ext."""
        if not isinstance(info, dict):
            return "unknown"

        selected_list = info.get("requested_formats") or []
        if not selected_list:
            selected_list = [info]

        parts = []
        for fmt in selected_list:
            if not isinstance(fmt, dict):
                continue
            fid = fmt.get("format_id", "?")
            height = fmt.get("height", "?")
            ext = fmt.get("ext", "?")
            vcodec = fmt.get("vcodec", "?")
            acodec = fmt.get("acodec", "?")
            parts.append(f"id={fid}, height={height}, ext={ext}, v={vcodec}, a={acodec}")

        return " | ".join(parts) if parts else "unknown"

    def _find_downloaded_file_path(self, info: Dict[str, Any]) -> Optional[str]:
        """Locate the final downloaded file path from yt-dlp result metadata."""
        if not isinstance(info, dict):
            return None

        candidates: List[str] = []

        filepath = info.get("filepath")
        if isinstance(filepath, str):
            candidates.append(filepath)

        filename = info.get("_filename")
        if isinstance(filename, str):
            candidates.append(filename)

        requested_downloads = info.get("requested_downloads") or []
        for item in requested_downloads:
            if isinstance(item, dict):
                item_path = item.get("filepath")
                if isinstance(item_path, str):
                    candidates.append(item_path)

        for path in candidates:
            if os.path.isfile(path):
                return path
        return None

    def _probe_video_height(self, file_path: str) -> Optional[int]:
        """Use ffprobe to read the saved file's first video-stream height."""
        ffprobe_path = shutil.which("ffprobe")
        if not ffprobe_path:
            return None

        cmd = [
            ffprobe_path,
            "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=height",
            "-of", "default=noprint_wrappers=1:nokey=1",
            file_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            return None

        out = result.stdout.strip()
        if out.isdigit():
            return int(out)
        return None
    
    def _format_duration(self, seconds: int) -> str:
        """Format duration in seconds to human readable format"""
        if not seconds:
            return "Unknown"
        
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        seconds = seconds % 60
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes:02d}:{seconds:02d}"
    
    def progress_hook(self, d: Dict[str, Any]) -> None:
        """Handle download progress updates"""
        if d['status'] == 'downloading':
            percent = d.get('_percent_str', 'N/A')
            speed = d.get('_speed_str', 'N/A')
            eta = d.get('_eta_str', 'N/A')
            self.root.after(0, lambda: self.status_var.set(
                f"Downloading... {percent} | Speed: {speed} | ETA: {eta}"))
        elif d['status'] == 'finished':
            filename = os.path.basename(d['filename'])
            self.root.after(0, lambda: self.log(f"📁 Saved: {filename}"))
    
    # Menu functions
    def show_settings(self) -> None:
        """Show settings dialog"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("Settings")
        settings_window.geometry("400x500")
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # Settings content
        main_frame = ttk.Frame(settings_window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Default quality
        ttk.Label(main_frame, text="Default Quality:", style="Heading.TLabel").pack(anchor=tk.W, pady=(0, 5))
        quality_var = tk.StringVar(value=self.config.get("default_quality", "best"))
        quality_combo = ttk.Combobox(main_frame, textvariable=quality_var,
                                   values=["best", "1080p", "720p", "480p", "360p", "240p", "worst"],
                                   state="readonly")
        quality_combo.pack(fill=tk.X, pady=(0, 20))
        
        # Max concurrent downloads
        ttk.Label(main_frame, text="Max Concurrent Downloads:", style="Heading.TLabel").pack(anchor=tk.W, pady=(0, 5))
        concurrent_var = tk.StringVar(value=str(self.config.get("max_concurrent_downloads", 3)))
        concurrent_spin = ttk.Spinbox(main_frame, from_=1, to=10, textvariable=concurrent_var)
        concurrent_spin.pack(fill=tk.X, pady=(0, 20))
        
        # Auto open folder
        auto_open_var = tk.BooleanVar(value=self.config.get("auto_open_folder", True))
        ttk.Checkbutton(main_frame, text="Auto open download folder after completion",
                       variable=auto_open_var).pack(anchor=tk.W, pady=(0, 20))
        
        # Default subtitle download
        subtitle_default_var = tk.BooleanVar(value=self.config.get("subtitle_download", False))
        ttk.Checkbutton(main_frame, text="Download subtitles by default",
                       variable=subtitle_default_var).pack(anchor=tk.W, pady=(0, 20))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(20, 0))
        
        def save_settings():
            self.config.set("default_quality", quality_var.get())
            self.config.set("max_concurrent_downloads", int(concurrent_var.get()))
            self.config.set("auto_open_folder", auto_open_var.get())
            self.config.set("subtitle_download", subtitle_default_var.get())
            self.max_concurrent = int(concurrent_var.get())
            messagebox.showinfo("Settings", "Settings saved successfully!")
            settings_window.destroy()
        
        ttk.Button(button_frame, text="Save", command=save_settings).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="Cancel", command=settings_window.destroy).pack(side=tk.RIGHT)
    
    def show_history(self) -> None:
        """Switch to history tab"""
        self.notebook.select(self.history_frame)
        self.refresh_history()
    
    def refresh_history(self) -> None:
        """Refresh the history display"""
        # Clear existing items
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        
        # Add history items
        history = self.history.get_history()
        for item in history:
            date_str = datetime.fromisoformat(item["timestamp"]).strftime("%Y-%m-%d %H:%M")
            self.history_tree.insert("", tk.END, values=(
                date_str,
                item["title"][:40] + "..." if len(item["title"]) > 40 else item["title"],
                item["platform"],
                item["status"],
                item["file_path"]
            ))
    
    def clear_history(self) -> None:
        """Clear download history"""
        if messagebox.askyesno("Confirm", "Are you sure you want to clear the download history?"):
            self.history.clear_history()
            self.refresh_history()
            self.log("🗑️ Download history cleared")
    
    def export_history(self) -> None:
        """Export download history to file"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                history = self.history.get_history()
                with open(file_path, 'w') as f:
                    json.dump(history, f, indent=2)
                messagebox.showinfo("Export", f"History exported to {file_path}")
                self.log(f"📤 History exported to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export history: {str(e)}")
    
    def import_urls(self) -> None:
        """Import URLs from file"""
        file_path = filedialog.askopenfilename(
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'r') as f:
                    urls = [line.strip() for line in f if line.strip()]
                
                for url in urls:
                    if url.startswith('http'):
                        queue_item = {
                            "url": url,
                            "platform": "auto",
                            "quality": self.config.get("default_quality", "best"),
                            "format": "video",
                            "subtitle": False,
                            "playlist": False,
                            "thumbnail": False,
                            "status": "Queued"
                        }
                        self.download_queue.append(queue_item)
                
                self.update_queue_display()
                self.notebook.select(self.queue_frame)
                messagebox.showinfo("Import", f"Imported {len(urls)} URLs to queue")
                self.log(f"📥 Imported {len(urls)} URLs from {file_path}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import URLs: {str(e)}")
    
    def update_ytdlp(self) -> None:
        """Update yt-dlp to latest version"""
        def update():
            try:
                self.log("🔄 Updating yt-dlp...")
                result = subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"], 
                                      capture_output=True, text=True)
                if result.returncode == 0:
                    self.root.after(0, lambda: self.log("✅ yt-dlp updated successfully!"))
                    self.root.after(0, lambda: messagebox.showinfo("Update", "yt-dlp updated successfully!"))
                else:
                    self.root.after(0, lambda: self.log(f"❌ Update failed: {result.stderr}"))
                    self.root.after(0, lambda: messagebox.showerror("Update Error", result.stderr))
            except Exception as e:
                error_msg = f"Update failed: {str(e)}"
                self.root.after(0, lambda: self.log(f"❌ {error_msg}"))
                self.root.after(0, lambda: messagebox.showerror("Update Error", error_msg))
        
        threading.Thread(target=update, daemon=True).start()
    
    def show_supported_sites(self) -> None:
        """Show supported sites"""
        sites_text = """
Supported Video Platforms:

🎥 Video Platforms:
• YouTube (youtube.com, youtu.be)
• Facebook (facebook.com, fb.watch)
• Instagram (instagram.com)
• TikTok (tiktok.com)
• Twitter/X (twitter.com, x.com)
• Vimeo (vimeo.com)
• Dailymotion (dailymotion.com)
• Twitch (twitch.tv)

📺 Live Streaming:
• YouTube Live
• Twitch Streams
• Facebook Live

🎵 Audio Platforms:
• SoundCloud
• Bandcamp
• Archive.org

And many more! yt-dlp supports 1000+ sites.
Visit: https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md
"""
        messagebox.showinfo("Supported Sites", sites_text)
    
    def show_shortcuts(self) -> None:
        """Show keyboard shortcuts"""
        shortcuts_text = """
Keyboard Shortcuts:

🖥️ Main Window:
• Ctrl+V: Paste URL
• Enter: Start Download
• Ctrl+Q: Quit Application

📋 Queue Management:
• Ctrl+A: Add to Queue
• Ctrl+P: Process Queue
• Delete: Remove Selected

💾 File Operations:
• Ctrl+S: Save Log
• Ctrl+O: Open Download Folder
• Ctrl+E: Export History

⚙️ Settings:
• Ctrl+,: Open Settings
• F1: Show Help
"""
        messagebox.showinfo("Keyboard Shortcuts", shortcuts_text)
    
    def show_about(self) -> None:
        """Show about dialog"""
        about_text = """Advanced Social Media Video Downloader v2.0

🎬 A comprehensive GUI application for downloading videos from
popular social media platforms and video hosting sites.

✨ Features:
• Multi-platform support (YouTube, Facebook, Instagram, TikTok, etc.)
• Batch downloads with queue management
• Multiple quality options
• Audio-only downloads
• Subtitle and thumbnail downloads
• Download history tracking
• Cross-platform compatibility

🛠️ Built with:
• Python 3.8+
• tkinter (GUI)
• yt-dlp (Download engine)

👨‍💻 Created by: Advanced Video Downloader Team
📅 Version: 2.0 (July 2025)

⚖️ Legal Notice:
Please respect copyright laws and terms of service
of the platforms you download from.
"""
        messagebox.showinfo("About", about_text)
    
    # Utility functions
    def clear_queue(self) -> None:
        """Clear the download queue"""
        if messagebox.askyesno("Confirm", "Are you sure you want to clear the download queue?"):
            self.download_queue.clear()
            self.update_queue_display()
            self.log("🗑️ Download queue cleared")
    
    def remove_selected_from_queue(self) -> None:
        """Remove selected items from queue"""
        selected_items = self.queue_tree.selection()
        if not selected_items:
            messagebox.showwarning("Warning", "Please select items to remove")
            return
        
        # Get indices of selected items
        indices_to_remove = []
        for item in selected_items:
            index = self.queue_tree.index(item)
            indices_to_remove.append(index)
        
        # Remove items (in reverse order to maintain indices)
        for index in sorted(indices_to_remove, reverse=True):
            if 0 <= index < len(self.download_queue):
                removed_item = self.download_queue.pop(index)
                self.log(f"🗑️ Removed from queue: {removed_item['url'][:50]}...")
        
        self.update_queue_display()
    
    def clear_all_downloads(self) -> None:
        """Clear all downloads (queue and stop active)"""
        if messagebox.askyesno("Confirm", "Stop all downloads and clear queue?"):
            self.stop_all_downloads()
            self.clear_queue()
    
    def stop_all_downloads(self) -> None:
        """Stop all active downloads"""
        # Note: yt-dlp doesn't provide easy cancellation, so we mark them as stopped
        for url in list(self.active_downloads.keys()):
            self.log(f"🛑 Stopping download: {url[:50]}...")
        
        self.active_downloads.clear()
        self.current_progress.stop()
        self.status_var.set("All downloads stopped")
        self.download_btn.config(state="normal")
    
    def log(self, message: str) -> None:
        """Add message to log with timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"
        self.log_text.insert(tk.END, log_message)
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def clear_log(self) -> None:
        """Clear the log display"""
        self.log_text.delete(1.0, tk.END)
        self.log("📝 Log cleared")
    
    def save_log(self) -> None:
        """Save log to file"""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'w') as f:
                    f.write(self.log_text.get(1.0, tk.END))
                messagebox.showinfo("Save Log", f"Log saved to {file_path}")
                self.log(f"💾 Log saved to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save log: {str(e)}")
    
    def open_download_folder(self) -> None:
        """Open the download folder"""
        if os.path.exists(self.download_dir):
            if sys.platform == "darwin":  # macOS
                subprocess.run(["open", self.download_dir])
            elif sys.platform == "win32":  # Windows
                os.startfile(self.download_dir)
            else:  # Linux
                subprocess.run(["xdg-open", self.download_dir])
            self.log(f"📂 Opened folder: {self.download_dir}")
        else:
            messagebox.showerror("Error", "Download directory not found")
    
    def load_settings(self) -> None:
        """Load saved settings"""
        self.quality_var.set(self.config.get("default_quality", "best"))
        self.platform_var.set(self.config.get("default_platform", "auto"))
        self.subtitle_var.set(self.config.get("subtitle_download", False))
    
    def center_window(self) -> None:
        """Center the window on screen"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

def main():
    """Main application entry point"""
    root = tk.Tk()
    
    # Set application icon (if available)
    try:
        # You can add an icon file here
        # root.iconbitmap("icon.ico")
        pass
    except:
        pass
    
    app = VideoDownloader(root)
    
    # Handle window close
    def on_closing():
        if app.active_downloads:
            if messagebox.askyesno("Quit", "Downloads are in progress. Do you want to quit anyway?"):
                app.stop_all_downloads()
                root.destroy()
        else:
            root.destroy()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    # Start the application
    root.mainloop()

if __name__ == "__main__":
    main()
