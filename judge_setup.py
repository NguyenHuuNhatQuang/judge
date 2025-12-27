import os
import shutil
import tempfile
import compiler

def prepare_sandbox(prob_id, original_file_path):
    sandbox_dir = tempfile.mkdtemp(prefix=f"judge_{prob_id}_")
    file_name = os.path.basename(original_file_path)
    dest_path = os.path.join(sandbox_dir, file_name)
    try:
        shutil.copy2(original_file_path, dest_path)
        return sandbox_dir, dest_path
    except Exception as e:
        shutil.rmtree(sandbox_dir)
        raise Exception(f"Failed to setup sandbox: {str(e)}")

def compile_submission(sandbox_dir, file_path, lang_config, log_callback):
    """
    Biên dịch code. Đảm bảo output .exe nằm trong sandbox.
    """
    ext, compile_cmd_tpl, run_cmd_tpl = lang_config
    
    # Tên file exe mong muốn (nằm trong sandbox)
    src_name = os.path.basename(file_path)
    base_name = os.path.splitext(src_name)[0]
    exe_name = base_name + (".exe" if os.name == 'nt' else "")
    exe_path = os.path.join(sandbox_dir, exe_name) # Đường dẫn tuyệt đối đích
    
    log_callback("Đang biên dịch...", "info")
    
    if "{exe}" in compile_cmd_tpl:
        # Mẹo: Thay thế trước {exe} thành đường dẫn tuyệt đối trong sandbox
        # để ép compiler xuất file vào đúng chỗ này.
        cmd_with_exe = compile_cmd_tpl.replace("{exe}", f'"{exe_path}"')
        
        # Gọi compiler với lệnh đã sửa
        # compiler.compile_source sẽ thay thế {src} còn lại
        compiled_exe, success, compile_log = compiler.compile_source(file_path, cmd_with_exe)
        
        # Kiểm tra file đích có tồn tại không
        if success and not os.path.exists(exe_path):
            # Nếu compiler trả về path khác (do logic nội bộ), thử copy về sandbox
            if compiled_exe and os.path.exists(compiled_exe) and compiled_exe != exe_path:
                try:
                    shutil.move(compiled_exe, exe_path)
                except:
                    exe_path = compiled_exe # Fallback dùng path của compiler
            else:
                success = False
                compile_log += "\nError: Output executable not found in sandbox."

        return exe_path, success, compile_log
    else:
        # Python / Interpreted
        return file_path, True, ""

def prepare_checker(checker_path):
    if not checker_path or not os.path.exists(checker_path): return None
    chk_out, chk_ok, _ = compiler.compile_source(checker_path, "g++ {src} -o {exe}")
    return chk_out if chk_ok else None

def cleanup_sandbox(sandbox_dir):
    if sandbox_dir and os.path.exists(sandbox_dir):
        try: shutil.rmtree(sandbox_dir)
        except: pass