import tkinter as tk
from tkinter import filedialog, messagebox
import os
from datetime import datetime
import sounddevice as sd
import soundfile as sf
import whisper
import numpy as np
import tempfile
import threading
import os

FFMPEG_BIN = r"C:\ffmpeg\bin"  # change if yours is different
os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ.get("PATH", "")

class VoiceNotesApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Voice Notes")
        self.root.geometry("600x400")

        self.selected_folder = None
        self.is_recording = False
        self.recording_data = []
        self.sample_rate = 16000  # Whisper works best with 16kHz
        self.selected_device = None  # Store selected microphone device
        self.selected_language = "english"  # Default language

        # Initialize Whisper model (using base model, can be changed to tiny, small, medium, large)
        self.whisper_model = None
        self.load_whisper_model()

        # Hide the main window initially
        self.root.withdraw()

        # Show setup wizard
        if self.show_setup_wizard():
            # Setup completed, show main window
            self.root.deiconify()
            self.create_widgets()
        else:
            # Setup cancelled, exit app
            self.root.destroy()

    def load_whisper_model(self):
        """Load Whisper model in a separate thread to avoid blocking UI"""
        def load_model():
            try:
                self.whisper_model = whisper.load_model("base")
                print("Whisper model loaded successfully")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load Whisper model:\n{str(e)}")

        thread = threading.Thread(target=load_model, daemon=True)
        thread.start()

    def show_setup_wizard(self):
        """Show setup wizard to configure language, folder, and microphone"""
        # Wait for Whisper model to load first
        self.wait_for_whisper_model()

        # Show unified setup form
        return self.show_unified_setup()

    def wait_for_whisper_model(self):
        """Wait for Whisper model to load"""
        wait_window = tk.Toplevel(self.root)
        wait_window.title("Loading...")
        wait_window.geometry("400x150")
        wait_window.resizable(False, False)

        # Center the window
        wait_window.update_idletasks()
        x = (wait_window.winfo_screenwidth() // 2) - (200)
        y = (wait_window.winfo_screenheight() // 2) - (75)
        wait_window.geometry(f"400x150+{x}+{y}")

        tk.Label(
            wait_window,
            text="⏳ Loading Whisper Model...",
            font=("Arial", 12, "bold"),
            pady=20
        ).pack()

        tk.Label(
            wait_window,
            text="Please wait while the AI model loads.\nThis may take a moment.",
            font=("Arial", 10),
            pady=10
        ).pack()

        def check_model():
            if self.whisper_model is not None:
                wait_window.destroy()
            else:
                wait_window.after(500, check_model)

        check_model()
        wait_window.grab_set()
        wait_window.wait_window()

    def show_unified_setup(self):
        """Show unified setup form with language, folder, and microphone selection"""
        # Get available microphones first
        try:
            devices = sd.query_devices()
            input_devices = []
            for i, d in enumerate(devices):
                if d['max_input_channels'] > 0:
                    try:
                        sd.check_input_settings(device=i, channels=1, samplerate=self.sample_rate)
                        input_devices.append((i, d['name']))
                    except:
                        pass

            if not input_devices:
                messagebox.showerror(
                    "No Microphone Found",
                    "No active microphone devices detected. Please connect a microphone and restart."
                )
                return False
        except Exception as e:
            messagebox.showerror("Error", f"Failed to detect microphones:\n{str(e)}")
            return False

        # Create setup window
        setup_window = tk.Toplevel(self.root)
        setup_window.title("Voice Notes Setup")

        # Cap window height to 80% of screen height
        screen_height = setup_window.winfo_screenheight()
        max_height = int(screen_height * 0.8)
        window_height = min(550 + (len(input_devices) * 30), max_height)

        setup_window.geometry(f"600x{window_height}")
        setup_window.resizable(False, False)

        # Center the window
        setup_window.update_idletasks()
        x = (setup_window.winfo_screenwidth() // 2) - (300)
        y = (setup_window.winfo_screenheight() // 2) - (window_height // 2)
        setup_window.geometry(f"600x{window_height}+{x}+{y}")

        # Header
        header_frame = tk.Frame(setup_window, bg="#2196F3", pady=20)
        header_frame.pack(fill=tk.X)

        tk.Label(
            header_frame,
            text="⚙️ Voice Notes Setup",
            font=("Arial", 16, "bold"),
            bg="#2196F3",
            fg="white"
        ).pack()
        # Main content (SCROLLABLE)
        container = tk.Frame(setup_window)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = tk.Scrollbar(container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Make inner frame width follow the canvas width (so it doesn't get cut)
        def resize_frame(event):
            canvas.itemconfig(canvas_window, width=event.width)

        canvas.bind("<Configure>", resize_frame)

        # Optional: mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # Use this as your main content parent from now on:
        main_frame = scrollable_frame

        # Language Section
        lang_section = tk.LabelFrame(main_frame, text="🌐 Language", font=("Arial", 12, "bold"), pady=10)
        lang_section.pack(fill=tk.X, pady=10)

        selected_lang = tk.StringVar(value="english")
        languages = [
            ("english", "🇬🇧 English"),
            ("spanish", "🇪🇸 Spanish"),
            ("italian", "🇮🇹 Italian")
        ]

        for lang_code, lang_name in languages:
            tk.Radiobutton(
                lang_section,
                text=lang_name,
                variable=selected_lang,
                value=lang_code,
                font=("Arial", 11),
                anchor=tk.W,
                pady=5
            ).pack(fill=tk.X, padx=20)

        # Folder Section
        folder_section = tk.LabelFrame(main_frame, text="📁 Notes Folder", font=("Arial", 12, "bold"), pady=10)
        folder_section.pack(fill=tk.X, pady=10)

        folder_label = tk.Label(
            folder_section,
            text="No folder selected",
            font=("Arial", 10),
            fg="gray",
            bg="#f0f0f0",
            relief=tk.SUNKEN,
            pady=10,
            anchor=tk.W
        )
        folder_label.pack(fill=tk.X, padx=20, pady=5)

        def browse_folder():
            folder_path = filedialog.askdirectory(title="Select Folder for Notes")
            if folder_path:
                self.selected_folder = folder_path
                folder_label.config(text=folder_path, fg="black")

        tk.Button(
            folder_section,
            text="Browse...",
            command=browse_folder,
            bg="#2196F3",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            cursor="hand2"
        ).pack(pady=5)

        # Microphone Section
        mic_section = tk.LabelFrame(main_frame, text="🎤 Microphone", font=("Arial", 12, "bold"), pady=10)
        mic_section.pack(fill=tk.X, pady=10)

        selected_mic = tk.IntVar(value=input_devices[0][0])

        for device_index, device_name in input_devices:
            tk.Radiobutton(
                mic_section,
                text=device_name,
                variable=selected_mic,
                value=device_index,
                font=("Arial", 10),
                anchor=tk.W,
                wraplength=520,
                justify=tk.LEFT,
                pady=5
            ).pack(fill=tk.X, padx=20)

        result = {"confirmed": False}

        def on_confirm():
            if not self.selected_folder:
                messagebox.showwarning("No Folder", "Please select a folder for your notes.")
                return

            self.selected_language = selected_lang.get()
            self.selected_device = selected_mic.get()
            result["confirmed"] = True
            setup_window.destroy()

        def on_cancel():
            result["confirmed"] = False
            setup_window.destroy()

        # Separator line
        separator = tk.Frame(setup_window, height=2, bg="#cccccc")
        separator.pack(fill=tk.X, pady=10)

        # Buttons frame with background
        btn_frame = tk.Frame(setup_window, bg="#f5f5f5", pady=20)
        btn_frame.pack(side=tk.BOTTOM, fill=tk.X)

        # Center buttons in the frame
        btn_container = tk.Frame(btn_frame, bg="#f5f5f5")
        btn_container.pack()

        tk.Button(
            btn_container,
            text="✓ Start Using Voice Notes",
            command=on_confirm,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 11, "bold"),
            width=25,
            height=2,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=10)

        tk.Button(
            btn_container,
            text="✗ Cancel",
            command=on_cancel,
            bg="#f44336",
            fg="white",
            font=("Arial", 11, "bold"),
            width=12,
            height=2,
            cursor="hand2"
        ).pack(side=tk.LEFT, padx=10)

        setup_window.grab_set()
        setup_window.wait_window()

        return result["confirmed"]

    def create_widgets(self):
        # Folder selection section
        folder_frame = tk.Frame(self.root, pady=10)
        folder_frame.pack(fill=tk.X, padx=20)

        self.folder_label = tk.Label(
            folder_frame,
            text=self.selected_folder if self.selected_folder else "No folder selected",
            fg="black" if self.selected_folder else "gray"
        )
        self.folder_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        select_folder_btn = tk.Button(
            folder_frame,
            text="Select Folder",
            command=self.select_folder,
            width=15
        )
        select_folder_btn.pack(side=tk.RIGHT)

        # Input field section with record button
        input_frame = tk.Frame(self.root)
        input_frame.pack(fill=tk.X, padx=20, pady=(10, 5))

        input_label = tk.Label(input_frame, text="Enter your note:", anchor=tk.W)
        input_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.record_btn = tk.Button(
            input_frame,
            text="🎤 Record",
            command=self.toggle_recording,
            bg="#2196F3",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15
        )
        self.record_btn.pack(side=tk.RIGHT)

        self.text_input = tk.Text(self.root, height=15, wrap=tk.WORD)
        self.text_input.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)

        # Save button
        save_btn = tk.Button(
            self.root,
            text="Save",
            command=self.save_note,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 12, "bold"),
            width=15,
            height=2
        )
        save_btn.pack(pady=20)

    def select_folder(self):
        folder_path = filedialog.askdirectory(title="Select Folder for Notes")
        if folder_path:
            self.selected_folder = folder_path
            self.folder_label.config(text=folder_path, fg="black")

    def save_note(self):
        if not self.selected_folder:
            messagebox.showwarning(
                "No Folder Selected",
                "Please select a folder first."
            )
            return

        content = self.text_input.get("1.0", tk.END).strip()
        if not content:
            messagebox.showwarning(
                "Empty Note",
                "Please enter some content before saving."
            )
            return

        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"note_{timestamp}.md"
        filepath = os.path.join(self.selected_folder, filename)

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)

            messagebox.showinfo(
                "Success",
                f"Note saved successfully!\n\n{filename}"
            )

            # Clear the input field after successful save
            self.text_input.delete("1.0", tk.END)

        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Failed to save note:\n{str(e)}"
            )

    def check_microphones(self):
        """Check for available microphones and let user select one"""
        try:
            devices = sd.query_devices()

            # Get only input devices that have max_input_channels > 0 and host API available
            input_devices = []
            for i, d in enumerate(devices):
                if d['max_input_channels'] > 0:
                    # Check if device is actually available by testing it
                    try:
                        # Quick test to see if device is accessible
                        sd.check_input_settings(device=i, channels=1, samplerate=self.sample_rate)
                        input_devices.append((i, d['name']))
                    except:
                        # Device is not currently available, skip it
                        pass

            if not input_devices:
                messagebox.showerror(
                    "No Microphone Found",
                    "No active microphone devices detected. Please connect a microphone and try again."
                )
                return False

            # If device already selected and still available, use it
            if self.selected_device is not None:
                device_indices = [d[0] for d in input_devices]
                if self.selected_device in device_indices:
                    return True

            # Create a simple selection dialog
            selection_window = tk.Toplevel(self.root)
            selection_window.title("Select Microphone")

            # Calculate height based on number of devices
            window_height = 200 + (len(input_devices) * 35)
            selection_window.geometry(f"450x{window_height}")
            selection_window.resizable(False, False)
            selection_window.transient(self.root)
            selection_window.grab_set()

            # Center the window
            selection_window.update_idletasks()
            x = (selection_window.winfo_screenwidth() // 2) - (450 // 2)
            y = (selection_window.winfo_screenheight() // 2) - (window_height // 2)
            selection_window.geometry(f"450x{window_height}+{x}+{y}")

            # Header
            header_frame = tk.Frame(selection_window, bg="#2196F3", pady=15)
            header_frame.pack(fill=tk.X)

            tk.Label(
                header_frame,
                text="🎤 Select a Microphone",
                font=("Arial", 14, "bold"),
                bg="#2196F3",
                fg="white"
            ).pack()

            # Device selection frame
            device_frame = tk.Frame(selection_window, pady=20)
            device_frame.pack(fill=tk.BOTH, expand=True, padx=20)

            selected_var = tk.IntVar(value=input_devices[0][0])

            # Create radio buttons for each device
            for device_index, device_name in input_devices:
                radio_frame = tk.Frame(device_frame, pady=5)
                radio_frame.pack(fill=tk.X)

                tk.Radiobutton(
                    radio_frame,
                    text=device_name,
                    variable=selected_var,
                    value=device_index,
                    font=("Arial", 10),
                    anchor=tk.W,
                    wraplength=400,
                    justify=tk.LEFT
                ).pack(fill=tk.X)

            result = {"confirmed": False}

            def on_confirm():
                self.selected_device = selected_var.get()
                result["confirmed"] = True
                selection_window.destroy()

            def on_cancel():
                result["confirmed"] = False
                selection_window.destroy()

            # Buttons frame at the bottom
            btn_frame = tk.Frame(selection_window, pady=15)
            btn_frame.pack(side=tk.BOTTOM, fill=tk.X)

            # Center the buttons
            btn_container = tk.Frame(btn_frame)
            btn_container.pack()

            tk.Button(
                btn_container,
                text="✓ Confirm",
                command=on_confirm,
                bg="#4CAF50",
                fg="white",
                font=("Arial", 11, "bold"),
                width=12,
                height=2,
                cursor="hand2"
            ).pack(side=tk.LEFT, padx=10)

            tk.Button(
                btn_container,
                text="✗ Cancel",
                command=on_cancel,
                bg="#f44336",
                fg="white",
                font=("Arial", 11, "bold"),
                width=12,
                height=2,
                cursor="hand2"
            ).pack(side=tk.LEFT, padx=10)

            # Wait for window to close
            selection_window.wait_window()

            return result["confirmed"]

        except Exception as e:
            messagebox.showerror(
                "Error",
                f"Failed to check microphones:\n{str(e)}"
            )
            return False

    def toggle_recording(self):
        """Toggle recording on/off"""
        if not self.is_recording:
            self.start_recording()
        else:
            self.stop_recording()

    def start_recording(self):
        """Start recording audio"""
        # Check for Whisper model
        if self.whisper_model is None:
            messagebox.showwarning(
                "Model Loading",
                "Whisper model is still loading. Please wait a moment and try again."
            )
            return

        # Check microphone permission
        if not self.check_microphones():
            return

        self.is_recording = True
        self.recording_data = []
        self.record_btn.config(text="⏹ Stop Recording", bg="#f44336")

        def record_audio():
            """Record audio in a separate thread"""
            try:
                with sd.InputStream(
                    device=self.selected_device,
                    samplerate=self.sample_rate,
                    channels=1,
                    dtype='float32'
                ) as stream:
                    while self.is_recording:
                        data, _ = stream.read(1024)
                        self.recording_data.append(data)
            except Exception as error:
                error_msg = str(error)
                self.root.after(0, lambda msg=error_msg: messagebox.showerror(
                    "Recording Error",
                    f"Failed to record audio:\n{msg}"
                ))
                self.is_recording = False
                self.root.after(0, lambda: self.record_btn.config(text="🎤 Record", bg="#2196F3"))

        # Start recording in a separate thread
        record_thread = threading.Thread(target=record_audio, daemon=True)
        record_thread.start()

    def stop_recording(self):
        """Stop recording and transcribe"""
        self.is_recording = False
        self.record_btn.config(text="🎤 Record", bg="#2196F3", state=tk.DISABLED)

        if not self.recording_data:
            messagebox.showwarning("No Audio", "No audio was recorded.")
            self.record_btn.config(state=tk.NORMAL)
            return

        # Transcribe in a separate thread
        thread = threading.Thread(target=self.transcribe_audio, daemon=True)
        thread.start()

    def transcribe_audio(self):
        """Transcribe recorded audio using Whisper"""
        temp_filename = None
        try:
            # Convert recording to numpy array
            audio_data = np.concatenate(self.recording_data, axis=0)

            # Create temporary file with proper Windows handling
            temp_fd, temp_filename = tempfile.mkstemp(suffix=".wav")
            os.close(temp_fd)  # Close the file descriptor immediately

            # Write audio data to the temporary file
            sf.write(temp_filename, audio_data, self.sample_rate)

            # Transcribe using Whisper with selected language
            result = self.whisper_model.transcribe(temp_filename, language=self.selected_language)
            transcribed_text = result["text"]

            # Insert transcribed text into the text input
            self.root.after(0, lambda text=transcribed_text: self.insert_transcribed_text(text))

        except Exception as error:
            error_msg = str(error)
            self.root.after(0, lambda msg=error_msg: messagebox.showerror(
                "Transcription Error",
                f"Failed to transcribe audio:\n{msg}"
            ))
        finally:
            # Clean up temp file if it exists
            if temp_filename and os.path.exists(temp_filename):
                try:
                    os.remove(temp_filename)
                except:
                    pass  # Ignore cleanup errors

            # Re-enable record button
            self.root.after(0, lambda: self.record_btn.config(state=tk.NORMAL))

    def insert_transcribed_text(self, text):
        """Insert transcribed text into the text input"""
        current_text = self.text_input.get("1.0", tk.END).strip()

        if current_text:
            self.text_input.insert(tk.END, "\n\n" + text)
        else:
            self.text_input.insert("1.0", text)

        messagebox.showinfo("Success", "Audio transcribed successfully!")


def main():
    root = tk.Tk()
    app = VoiceNotesApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
