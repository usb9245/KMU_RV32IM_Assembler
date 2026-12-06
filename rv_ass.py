import os
import sys

import fun.ass_input as ass_in
import fun.ass_output as ass_out

# 매개변수로 주어진 파일이 없을때 종료
if len(sys.argv) <= 2 : 
    print("Error: 변환할 파일명, 출력할 파일명을 입력해야 합니다.")
    print(f"사용법: python { sys.argv[0] } input.s output.bin")
    exit(-1)

# 입력 파일 검증 및 스트림 열기
filename_input = os.path.abspath(sys.argv[1])
file_input = None
try: 
    file_input = open(filename_input, mode = 'r', encoding = "utf-8")
except FileNotFoundError :
    print(f"Input File Error: { filename_input } 파일이 존재하지 않습니다.")
    exit(-1)

# 출력 파일 검증 및 스트림 열기
filename_output = os.path.abspath(sys.argv[2])
file_output = None
try: 
    file_output = open(filename_output, mode = "xb")
except FileExistsError :
    print(f"Output File Error: { filename_output } 파일이 이미 존재합니다.")
    file_input.close()
    exit(-1)


print("RV32IM 어셈블을 시작합니다.")
print(f"입력 파일: {filename_input}")
print(f"출력 파일: {filename_output}")
print('=' * 16)

parsed_input = []

try :
    print("입력 파일 파싱을 시작합니다.")
    parsed_input = ass_in.parse(file_input)

    print("파싱이 정상적으로 완료되었습니다.")
    file_input.close()
except Exception as e :
    print(f"Input File Error: {e}")
    file_input.close()
    file_output.close()
    exit(-1)

print('=' * 16)

try :
    print("어셈블 파일 출력을 시작합니다.")
    ass_out.make(file_output, parsed_input)

    print("출력이 정상적으로 완료되었습니다.")
    file_output.close()
except Exception as e :
    print(f"Output File Error: {e}")
    file_output.close()
    exit(-1)