import subprocess
import time
import psutil
import os
import traceback # Thêm thư viện này để lấy nội dung lỗi

def run_process_with_monitor(run_args, input_file_path, output_file_path, time_limit, memory_limit_mb, working_dir=None):
    startupinfo = None
    if os.name == 'nt':
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

    start_time = time.time()
    max_memory = 0.0
    status = "OK"
    exit_code = 0
    buffer_time = 0.5 
    
    try:
        # Kiểm tra file input có tồn tại không trước khi mở
        if not os.path.exists(input_file_path):
            return f"Input Not Found: {os.path.basename(input_file_path)}", 0, 0, 0

        with open(input_file_path, "r") as f_in:
            with open(output_file_path, "w") as f_out:
                proc = subprocess.Popen(
                    run_args, 
                    stdin=f_in, 
                    stdout=f_out, 
                    stderr=subprocess.DEVNULL,
                    startupinfo=startupinfo,
                    cwd=working_dir
                )
                
                try:
                    process = psutil.Process(proc.pid)
                    while proc.poll() is None:
                        try:
                            mem_info = process.memory_info()
                            mem_mb = mem_info.rss / 1024 / 1024 
                            max_memory = max(max_memory, mem_mb)
                            if max_memory > memory_limit_mb:
                                status = "MLE"
                                proc.kill(); break
                        except: break
                            
                        if time.time() - start_time > time_limit + buffer_time:
                            status = "TLE"
                            proc.kill(); break
                        time.sleep(0.01)
                except: pass
                
                try: proc.wait(timeout=0.1)
                except subprocess.TimeoutExpired:
                    if status == "OK": proc.kill(); status = "TLE"

                exit_code = proc.returncode

    except Exception as e:
        # --- SỬA LỖI: TRẢ VỀ NỘI DUNG LỖI CỤ THỂ ---
        err_msg = str(e)
        if isinstance(e, FileNotFoundError):
            err_msg = f"Exe/Cmd Not Found: {run_args[0]}"
        return f"SysErr: {err_msg}", 0, 0, 0
    
    duration = time.time() - start_time
    if status == "OK" and duration > time_limit:
        status = "TLE"; duration = time_limit
    
    if status == "MLE": pass
    elif duration > time_limit: status = "TLE"; duration = time_limit
    elif exit_code != 0: status = "RTE"
    
    return status, duration, max_memory, exit_code