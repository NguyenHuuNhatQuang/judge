import os
import executor
from utils import normalize

def verify(input_file, user_output_file, expected_output_file, checker_exe):
    """
    Kiểm tra kết quả của một test case.
    Trả về: (status, fraction, feedback)
    """
    status = "WA"
    fraction = 0.0
    feedback = ""

    if not os.path.exists(expected_output_file):
        return "No Output File", 0.0, "Expected output not found"

    if checker_exe:
        # === DÙNG CUSTOM CHECKER ===
        # Chạy checker: checker <inp> <user_out> <expect_out>
        chk_res = executor.subprocess.run(
            [checker_exe, input_file, user_output_file, expected_output_file], 
            capture_output=True, text=True
        )
        
        feedback = chk_res.stdout.strip()
        
        if chk_res.returncode == 0:
            # Checker trả về 0 -> Mặc định là AC (1.0)
            status = "AC"
            fraction = 1.0
            # Nếu stderr có số, ưu tiên lấy số đó làm điểm (cho trường hợp AC nhưng điểm lẻ)
            if chk_res.stderr.strip():
                try: fraction = float(chk_res.stderr.strip())
                except: pass
        else:
            # Checker trả về khác 0 -> Mặc định là WA (0.0)
            status = "WA"
            fraction = 0.0
            # Nếu stderr có số > 0 -> Partial Accepted
            if chk_res.stderr.strip():
                try:
                    val = float(chk_res.stderr.strip())
                    if val > 0:
                        fraction = val
                        status = "Partial"
                except: pass
    else:
        # === SO SÁNH MẶC ĐỊNH (BYTE-BY-BYTE) ===
        try:
            with open(user_output_file, "r") as f_user: 
                user_out = normalize(f_user.read())
            with open(expected_output_file, "r") as f_exp: 
                exp_out = normalize(f_exp.read())
            
            if user_out == exp_out: 
                status = "AC"
                fraction = 1.0
            else: 
                status = "WA"
                fraction = 0.0
                feedback = "Output mismatch"
        except Exception as e:
            status = "Judge Error"
            feedback = str(e)

    return status, fraction, feedback