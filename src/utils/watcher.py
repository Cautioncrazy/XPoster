import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import threading
import queue

class ImageHandler(FileSystemEventHandler):
    def __init__(self, image_queue):
        self.image_queue = image_queue

    def on_created(self, event):
        if event.is_directory:
            return

        # Only process image files
        if event.src_path.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
            # Push to queue immediately; a worker thread can handle the write-delay
            # without blocking the watchdog observer loop.
            self.image_queue.put(event.src_path)

class DirectoryWatcher:
    def __init__(self, directory_to_watch="images/"):
        self.directory = directory_to_watch
        self.image_queue = queue.Queue()
        self.observer = Observer()
        self.handler = ImageHandler(self.image_queue)

    def start(self):
        import os
        if not os.path.exists(self.directory):
            os.makedirs(self.directory)

        self.observer.schedule(self.handler, self.directory, recursive=False)
        self.observer.start()

    def stop(self):
        self.observer.stop()
        self.observer.join()

    def get_new_image(self):
        try:
            # Non-blocking get
            return self.image_queue.get_nowait()
        except queue.Empty:
            return None

watcher = DirectoryWatcher()
