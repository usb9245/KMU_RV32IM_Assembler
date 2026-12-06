def to_token(line) :
    # 문자열인 경우 문자열 사이 공백 수동으로 제거
    if line[:5] == ".asci" :
        si = line.find(' ')
        qfi = line.find('"')

        # 문자열 끝 찾기
        qli = qfi
        t = qli
        while True :
            t = line.find('"', qli + 1)

            if t == -1 : break
            qli = t

            # 큰따옴표 왼쪽 글자가 escape 글자가 아니면 진짜 끝 = 종료
            if line[qli - 1] != '\\' : break

        rop = line[:si]
        rst = line[qfi + 1:qli].encode("utf-8").decode("unicode_escape") # 문자열에 escape 글자 들어가있는 경우 변환

        return [rop, rst]


    # 문자열 입력이 아니면 그냥 split해서 반환
    # 뒤에 주석 날리기
    line = line.split('#')[0]

    # 공백으로 나눌 수 있게끔 명령어들 사이 공백으로 변환
    line = line.replace(',', ' ').replace(':', ': ')

    return line.split()


def parse(f) :
    # 데이터 기록용
    data = []
    text = []
    bss = []
    output = []

    # 상수/변수 넣을 dict
    glb_var = {
        "TEXT_START": 0x00010000,
        "_stack_top": 0x00040000
    }
    data_var = dict()
    text_var = dict()
    bss_var = dict()

    cur_st = 'T'
    data_size = 0
    bss_size = 0

    def var_in(k) :
        if   cur_st == "T" : text_var[k] = (len(text) * 4) + 0x00010000
        elif cur_st == "D" : data_var[k] = data_size
        elif cur_st == "B" : bss_var[k]  = bss_size
        else : raise ValueError(f"var_in key error C:{cur_st} K:{k}")

    def var_out(k) :
        # 라벨로 있는 경우
        if   k in glb_var  : return  glb_var[k]
        elif k in text_var : return text_var[k]
        elif k in data_var : return data_var[k]
        elif k in bss_var  : return  bss_var[k]

        # 문자열, 숫자인 경우
        try :
            if k[0] == "'" : 
                #return ord(k[1]) # <- 이스케이프문자가싫다
                value = k[1:-1]
                value = value.encode("utf-8").decode("unicode_escape")
                return ord(value)
            return int(k, 0)
        except :
            raise ValueError(f"var_out key error C:{cur_st} K:{k}")

    # 레지스터
    reg_var = {
        "zero":0, "ra": 1, "sp": 2, "gp":  3, 
        "tp":  4, "t0": 5, "t1": 6, "t2":  7, 
        "s0":  8, "fp": 8, "s1": 9, "a0": 10, 
        "a1": 11, "a2":12, "a3":13, "a4": 14, 
        "a5": 15, "a6":16, "a7":17, "s2": 18, 
        "s3": 19, "s4":20, "s5":21, "s6": 22, 
        "s7": 23, "s8":24, "s9":25, "s10":26, 
        "s11":27, "t3":28, "t4":29, "t5": 30, 
        "t6": 31
    }

    # x0 ~ x31
    for i in range(32) : 
        reg_var[f"x{i}"] = i


    for cmd in f.readlines() :
        cmd = cmd.strip()
        cmd_spl = to_token(cmd)

        # 빈 줄, 주석은 continue
        if len(cmd_spl) == 0 or cmd[0] == '#' : 
            continue

        # 라벨 감지
        # 첫 토큰에 ':'이 포함된 경우를 감지
        if cmd_spl[0][-1] == ':' : 
            # 라벨 주소 저장
            var_in(cmd_spl[0][:-1])

            # 라벨이 없는 상태로 만들기
            cmd = cmd[len(cmd_spl[0]):].lstrip()
            cmd_spl = to_token(cmd)

            # 빈 줄 감지 다시
            if len(cmd_spl) == 0 : continue

        # 지시어
        if cmd_spl[0][0] == '.' :
            # 배치 지시어
            if cmd_spl[0] == ".text" :
                cur_st = "T"

            elif cmd_spl[0] == ".data" :
                cur_st = "D"

            elif cmd_spl[0] == ".bss" :
                cur_st = "B"

            # 이름
            elif cmd_spl[0] == ".equ" :
                glb_var[cmd_spl[1]] = var_out(" ".join(cmd_spl[2:]))

            elif cmd_spl[0] == ".global" or cmd_spl[0] == ".globl" :
                pass

            # 데이터
            elif cmd_spl[0] == ".byte" :
                for v in cmd_spl[1:] :
                    data.append([".byte", v])
                    data_size += 1

            elif cmd_spl[0] == ".half" :
                for v in cmd_spl[1:] :
                    data.append([".half", v])
                    data_size += 2

            elif cmd_spl[0] == ".word" :
                for v in cmd_spl[1:] :
                    data.append([".word", v])
                    data_size += 4

            elif cmd_spl[0] == ".ascii" or cmd_spl[0] == ".asciz" :
                value = cmd_spl[1]
                if cmd_spl[0] == ".asciz" : value += '\0'
                data.append([cmd_spl[0], value])
                data_size += len(value)

            # 정렬용                
            elif cmd_spl[0] == ".space" :
                size = var_out(cmd_spl[1])
                if cur_st == "D" :
                    data.append([".space", size])
                    data_size += size
                elif cur_st == "B" :
                    bss.append(size)
                    bss_size += size

            elif cmd_spl[0] == ".align" :
                align = 1 << var_out(cmd_spl[1])

                if cur_st == "T" :
                    while ((len(text) * 4) + 0x00010000) % align :
                        text.append([".align"])
                
                elif cur_st == "D" :
                    size = (-data_size) % align
                    data.append([".space", size])
                    data_size += size
                
                elif cur_st == "B" :
                    size = (-bss_size) % align
                    bss.append(size)
                    bss_size += size

            else : raise ValueError(f"Parse Error: 미지원 명령어 {cmd_spl[0]}")

        # li, la 확장 명령어 처리 (명령어 2개로 나누기)
        elif cmd_spl[0] == "li" :
            value = " ".join(cmd_spl[2:])

            text.append(["li_lui", cmd_spl[1], value]) # 작은 수여도 일단 2개로 나눠넣기
            text.append(["li_addi", cmd_spl[1], value])

        elif cmd_spl[0] == "la" :
            text.append(["la_hi", cmd_spl[1], cmd_spl[2]])
            text.append(["la_lo", cmd_spl[1], cmd_spl[2]])

        # text 명령어들은 밑에서 제대로 처리
        else :
            text.append(cmd_spl)

    # 메모리 배치 상수 설정
    text_end = (len(text) * 4) + 0x00010000

    glb_var["_data_start"] = (text_end + 15) & ~15
    glb_var["_bss_start"] = (glb_var["_data_start"] + data_size + 15) & ~15
    glb_var["_bss_end"] = glb_var["_bss_start"] + bss_size

    # data, bss offset 적용
    for k in data_var : 
        data_var[k] += glb_var["_data_start"]
    
    for k in bss_var : 
        bss_var[k] += glb_var["_bss_start"]

    # ===

    # 미리 저장해둔 text 후처리 작업

    # 명령어별 funct3 / (funct3, funct7) list
    r_cmd = {
        "add":    (0b000, 0b0000000), "sub":   (0b000, 0b0100000),
        "sll":    (0b001, 0b0000000), "slt":   (0b010, 0b0000000),
        "sltu":   (0b011, 0b0000000), "xor":   (0b100, 0b0000000),
        "srl":    (0b101, 0b0000000), "sra":   (0b101, 0b0100000),
        "or":     (0b110, 0b0000000), "and":   (0b111, 0b0000000),
        "mul":    (0b000, 0b0000001), "mulh":  (0b001, 0b0000001),
        "mulhsu": (0b010, 0b0000001), "mulhu": (0b011, 0b0000001),
        "div":    (0b100, 0b0000001), "divu":  (0b101, 0b0000001),
        "rem":    (0b110, 0b0000001), "remu":  (0b111, 0b0000001)
    }
    i_cmd = {
        "addi": 0b000, "slti": 0b010, "sltiu": 0b011, "xori": 0b100,
        "ori":  0b110, "andi": 0b111, "slli":  0b001, "srli": 0b101,
        "srai": 0b101
    }
    l_cmd = {
        "lb":  0b000, "lh": 0b001, "lw": 0b010, "lbu": 0b100,
        "lhu": 0b101
    }
    s_cmd = {
        "sb": 0b000, "sh": 0b001, "sw": 0b010
    }
    b_cmd = {
        "beq":  0b000, "bne":  0b001, "blt": 0b100, "bge": 0b101,
        "bltu": 0b110, "bgeu": 0b111
    }
    c_cmd = {
        "csrrw":  0b001, "csrrs":  0b010, "csrrc": 0b011, "csrrwi": 0b101,
        "csrrsi": 0b110, "csrrci": 0b111
    }
    c_var = {
        "mstatus": 0x300, "mie": 0x304, "mtvec": 0x305, "mscratch": 0x340,
        "mepc": 0x341, "mcause": 0x342, "mtval": 0x343, "mip": 0x344,
        "mhartid": 0xF14
    }
    f_cmd = {
        "ecall": 0x00000073, "ebreak": 0x00100073, "fence": 0x0FF0000F, "mret": 0x30200073,
        "wfi":   0x10500073
    }

    pc = glb_var["TEXT_START"]
    for cmd_spl in text :
        op = cmd_spl[0]

        # .align 때문에 들어간 빈 명령 자리
        if op == ".align" :
            output.append(["raw", b'\0' * 4])
            pc += 4
            continue

        # 가상 명령어 바꾸기
        if op == "nop" :
            cmd_spl = ["addi", "zero", "zero", "0"]

        elif op == "mv" :
            cmd_spl = ["addi", cmd_spl[1], cmd_spl[2], "0"]

        elif op == "not" :
            cmd_spl = ["xori", cmd_spl[1], cmd_spl[2], "-1"]

        elif op == "neg" :
            cmd_spl = ["sub", cmd_spl[1], "zero", cmd_spl[2]]

        elif op == "j" :
            cmd_spl = ["jal", "zero", cmd_spl[1]]

        elif op == "call" :
            cmd_spl = ["jal", "ra", cmd_spl[1]]

        elif op == "jr" :
            cmd_spl = ["jalr", "zero", "0(" + cmd_spl[1] + ")"]

        elif op == "jal" and len(cmd_spl) == 2 : 
            cmd_spl = ["jal", "ra", cmd_spl[1]]

        elif op == "ret" :
            cmd_spl = ["jalr", "zero", "0(ra)"]

        elif op == "beqz" :
            cmd_spl = ["beq", cmd_spl[1], "zero", cmd_spl[2]]

        elif op == "bnez" :
            cmd_spl = ["bne", cmd_spl[1], "zero", cmd_spl[2]]

        elif op == "bltz" :
            cmd_spl = ["blt", cmd_spl[1], "zero", cmd_spl[2]]

        elif op == "bgez" :
            cmd_spl = ["bge", cmd_spl[1], "zero", cmd_spl[2]]

        elif op == "bgtz" :
            cmd_spl = ["blt", "zero", cmd_spl[1], cmd_spl[2]]

        elif op == "blez" :
            cmd_spl = ["bge", "zero", cmd_spl[1], cmd_spl[2]]

        elif op == "bgt" :
            cmd_spl = ["blt", cmd_spl[2], cmd_spl[1], cmd_spl[3]]

        elif op == "ble" :
            cmd_spl = ["bge", cmd_spl[2], cmd_spl[1], cmd_spl[3]]

        elif op == "bgtu" :
            cmd_spl = ["bltu", cmd_spl[2], cmd_spl[1], cmd_spl[3]]

        elif op == "bleu" :
            cmd_spl = ["bgeu", cmd_spl[2], cmd_spl[1], cmd_spl[3]]

        elif op == "csrr" :
            cmd_spl = ["csrrs", cmd_spl[1], cmd_spl[2], "zero"]

        elif op == "csrw" :
            cmd_spl = ["csrrw", "zero", cmd_spl[1], cmd_spl[2]]

        elif op == "csrs" :
            cmd_spl = ["csrrs", "zero", cmd_spl[1], cmd_spl[2]]

        elif op == "csrc" :
            cmd_spl = ["csrrc", "zero", cmd_spl[1], cmd_spl[2]]

        elif op == "csrwi" :
            cmd_spl = ["csrrwi", "zero", cmd_spl[1], cmd_spl[2]]

        elif op == "csrsi" :
            cmd_spl = ["csrrsi", "zero", cmd_spl[1], cmd_spl[2]]

        elif op == "csrci" :
            cmd_spl = ["csrrci", "zero", cmd_spl[1], cmd_spl[2]]

        # li, la용 가상 명령어
        elif op == "li_lui" :
            value = var_out(cmd_spl[2])

            # 작은 수면 lui 생략
            if -2048 <= value <= 2047 :
                cmd_spl = ["addi", "zero", "zero", "0"] 

            else :
                hi = (value + 0x800) >> 12
                cmd_spl = ["lui", cmd_spl[1], str(hi)]

        elif op == "li_addi" :
            value = var_out(cmd_spl[2])

            if -2048 <= value <= 2047 :
                cmd_spl = ["addi", cmd_spl[1], "zero", str(value)]

            else :
                hi = (value + 0x800) >> 12
                lo = value - (hi << 12)

                cmd_spl = ["addi", cmd_spl[1], cmd_spl[1], str(lo)]

        elif op == "la_hi" :
            address = var_out(cmd_spl[2])
            offset = address - pc
            hi = (offset + 0x800) >> 12

            cmd_spl = ["auipc", cmd_spl[1], str(hi)]

        elif op == "la_lo" :
            address = var_out(cmd_spl[2])
            offset = address - (pc - 4)
            hi = (offset + 0x800) >> 12
            lo = offset - (hi << 12)

            cmd_spl = ["addi", cmd_spl[1], cmd_spl[1], str(lo)]

        # 위에서 바뀌었으면 다시한번
        op = cmd_spl[0]

        # R-type
        if op in r_cmd :
            rd = reg_var[cmd_spl[1]]
            rs1 = reg_var[cmd_spl[2]]
            rs2 = reg_var[cmd_spl[3]]
            funct3, funct7 = r_cmd[op]

            output.append(["R", rd, rs1, rs2, funct3, funct7])

        # I-type
        elif op in i_cmd :
            rd = reg_var[cmd_spl[1]]
            rs1 = reg_var[cmd_spl[2]]
            value = var_out(" ".join(cmd_spl[3:]))

            if op == "srai" : value |= 0b010000000000

            output.append(["I", rd, rs1, value, i_cmd[op], 0b0010011])

        # load
        elif op in l_cmd :
            mem = cmd_spl[2].replace(')', '').split('(')
            if mem[0] == "" : mem[0] = "0"

            rd = reg_var[cmd_spl[1]]
            rs1 = reg_var[mem[1]]
            value = var_out(mem[0])
 
            funct3 = l_cmd[op]
            opcode = 0b0000011
            
            output.append(["I", rd, rs1, value, funct3, opcode])

        # jalr
        elif op == "jalr" :
            mem = cmd_spl[2].replace(')', '').split('(')
            if mem[0] == "" : mem[0] = "0"

            rd = reg_var[cmd_spl[1]]
            rs1 = reg_var[mem[1]]
            value = var_out(mem[0])

            funct3 = 0b000
            opcode = 0b1100111
            
            output.append(["I", rd, rs1, value, funct3, opcode])

        # S-type
        elif op in s_cmd :
            mem = cmd_spl[2].replace(')', '').split('(')
            if mem[0] == "" : mem[0] = "0"

            rs1 = reg_var[mem[1]]
            rs2 = reg_var[cmd_spl[1]]
            value = var_out(mem[0])
            output.append(["S", rs1, rs2, value, s_cmd[op]])

        # B-type
        elif op in b_cmd :
            rs1 = reg_var[cmd_spl[1]]
            rs2 = reg_var[cmd_spl[2]]
            label = cmd_spl[3]
            offset = var_out(label)

            if (label in text_var) or (label in data_var) or (label in bss_var) : 
                offset -= pc
            
            output.append(["B", rs1, rs2, offset, b_cmd[op]])

        # U-type
        elif op == "lui" :
            rd = reg_var[cmd_spl[1]]
            value = var_out(cmd_spl[2])
            opcode = 0b0110111

            output.append(["U", rd, value, opcode])

        elif op == "auipc" :
            rd = reg_var[cmd_spl[1]]
            value = var_out(cmd_spl[2])
            opcode = 0b0010111

            output.append(["U", rd, value, opcode])

        # J-type
        elif op == "jal" :
            rd = reg_var[cmd_spl[1]]
            label = cmd_spl[2]
            offset = var_out(label)

            if (label in text_var) or (label in data_var) or (label in bss_var) : 
                offset -= pc 

            output.append(["J", rd, offset])

        # CSR
        elif op in c_cmd :
            rd = reg_var[cmd_spl[1]]
            
            if cmd_spl[2] in c_var : 
                csr = c_var[cmd_spl[2]]
            else : 
                csr = var_out(cmd_spl[2])

            if op == "csrrwi" or op == "csrrsi" or op == "csrrci" :
                rs1 = var_out(cmd_spl[3])
            else : 
                rs1 = reg_var[cmd_spl[3]]

            output.append(["CSR", rd, csr, rs1, c_cmd[op]])

        # 값이 정해진 명령어
        elif op in f_cmd :
            output.append(["raw", f_cmd[op].to_bytes(4, byteorder = "little")])

        else : raise ValueError(f"Parse Error: 미지원 명령어 {op}")
        pc += 4

    # text가 16바이트 크기로 안떨어지면 그만큼 padding 추가
    padding = glb_var["_data_start"] - text_end
    if padding : output.append(["raw", b'\0' * padding])

    # data 처리
    for d in data :
        if d[0] == ".space" : 
            output.append(["raw", b'\0' * d[1]])

        elif d[0] == ".byte" : 
            output.append(["raw", (var_out(d[1]) & 0xFF).to_bytes(1, byteorder = "little")])

        elif d[0] == ".half" :
            output.append(["raw", (var_out(d[1]) & 0xFFFF).to_bytes(2, byteorder = "little")])

        elif d[0] == ".word" : 
            output.append(["raw", (var_out(d[1]) & 0xFFFFFFFF).to_bytes(4, byteorder = "little")])

        elif d[0] == ".ascii" or d[0] == ".asciz" :
            output.append(["raw", d[1].encode("utf-8")])

    return output
