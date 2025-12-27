import os
import shutil
import re
from datetime import datetime
import tkinter as tk

ARCHIVE_DIR = "archived_submissions"

def normalize(text):
    if not text: return ""
    return "\n".join([line.strip() for line in text.strip().splitlines()])

def archive_submission(original_path, prob_id):
    if not os.path.exists(original_path): return None
    target_dir = os.path.join(ARCHIVE_DIR, prob_id)
    os.makedirs(target_dir, exist_ok=True)
    filename = os.path.basename(original_path)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    new_filename = f"{timestamp}_{filename}"
    target_path = os.path.join(target_dir, new_filename)
    try:
        shutil.copy2(original_path, target_path)
        return target_path
    except Exception as e:
        print(f"Error archiving: {e}")
        return original_path

def insert_ansi_text(widget, text):
    """
    Phân tích mã màu ANSI cải tiến.
    Bắt được cả \x1b[K (Clear line) và các mã màu phức tạp.
    """
    # Regex bắt tất cả chuỗi bắt đầu bằng ESC [ và kết thúc bằng chữ cái
    # Ví dụ: \x1b[01;31m hoặc \x1b[K
    ansi_re = re.compile(r'(\x1b\[[\d;]*[a-zA-Z])')
    
    color_map = {
        '30': 'black', '31': 'red', '32': '#00aa00', '33': '#cc9900',
        '34': 'blue', '35': 'purple', '36': 'teal', '37': 'gray',
        '90': 'gray', '91': 'red', '92': 'green', '93': 'orange',
        '94': 'blue', '95': 'purple', '96': 'cyan', '97': 'white',
        '01': 'bold', '1': 'bold'
    }

    parts = ansi_re.split(text)
    tags = [] 
    
    for part in parts:
        if part.startswith('\x1b['):
            # Đây là mã điều khiển
            seq = part[2:-1] # Bỏ \x1b[ và ký tự cuối
            cmd = part[-1]   # Ký tự lệnh (m, K, A...)
            
            if cmd == 'm': # Lệnh màu sắc (SGR)
                if not seq or seq == '0':
                    tags = [] # Reset
                else:
                    codes = seq.split(';')
                    for code in codes:
                        if code == '0': tags = []
                        elif code in color_map: tags.append(color_map[code])
            # Nếu cmd == 'K' (Erase in line) hoặc mã khác -> Bỏ qua, không in ra text
        else:
            # Nội dung văn bản
            if part:
                current_tags = tuple(tags)
                for tag in tags:
                    if tag == 'bold':
                        widget.tag_configure('bold', font=("Consolas", 10, "bold"))
                    else:
                        widget.tag_configure(tag, foreground=tag)
                
                widget.insert(tk.END, part, current_tags)
    
    widget.see(tk.END)