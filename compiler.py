import os
import subprocess
import shlex

def compile_source(source_file, compile_cmd_template):
    """
    Biên dịch mã nguồn dựa trên template lệnh.
    Trả về: (đường dẫn exe, thành công?, log biên dịch)
    """
    # Nếu không có lệnh biên dịch (ví dụ Python), trả về chính nó
    if not compile_cmd_template or compile_cmd_template.strip() == "":
        return source_file, True, ""
        
    # Xác định tên file output
    if os.name == 'nt':
        exe_file = source_file.rsplit('.', 1)[0] + ".exe"
    else:
        exe_file = source_file.rsplit('.', 1)[0]
        
    # Ép buộc G++ hiển thị màu (ANSI color) để hiện lên Log đẹp hơn
    cmd_template_colored = compile_cmd_template
    if "g++" in compile_cmd_template and "-fdiagnostics-color" not in compile_cmd_template:
        cmd_template_colored += " -fdiagnostics-color=always"

    # Thay thế placeholder
    cmd_str = cmd_template_colored.replace("{src}", f'"{source_file}"').replace("{exe}", f'"{exe_file}"')
    cmd_args = shlex.split(cmd_str)
    
    # Cấu hình ẩn cửa sổ trên Windows
    startupinfo = None
    if os.name == 'nt':
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        
    try:
        # Chạy lệnh biên dịch và bắt lấy output (stdout + stderr)
        result = subprocess.run(
            cmd_args, 
            stdout=subprocess.PIPE, 
            stderr=subprocess.PIPE, 
            text=True, 
            startupinfo=startupinfo
        )
        
        compile_log = result.stdout + result.stderr
        success = (result.returncode == 0)
        
        return exe_file, success, compile_log
            
    except Exception as e:
        return None, False, str(e)