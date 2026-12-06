def convert_R(line) :
    # funct7(7) + rs2(5) + rs1(5) + funct3(3) + rd(5) + opcode(7)

    rd = line[1]
    rs1 = line[2]
    rs2 = line[3]
    funct3 = line[4]
    funct7 = line[5]

    result = 0
    result |= funct7 << 25
    result |= rs2 << 20
    result |= rs1 << 15
    result |= funct3 << 12
    result |= rd << 7
    result |= 0b0110011 # opcode
    return result


def convert_I(line) :
    # imm[11:0] + rs1(5) + funct3(3) + rd(5) + opcode(7)

    rd = line[1]
    rs1 = line[2]
    imm = line[3]
    funct3 = line[4]
    opcode = line[5]
    imm = imm & 0xfff # 즉시값 음수 방지

    result = 0
    result |= imm << 20
    result |= rs1 << 15
    result |= funct3 << 12
    result |= rd << 7
    result |= opcode
    return result


def convert_S(line) :
    # imm[11:5] + rs2(5) + rs1(5) + funct3(3) + imm[4:0] + opcode(7)

    rs1 = line[1]
    rs2 = line[2]
    imm = line[3]
    funct3 = line[4]
    imm = imm & 0xfff # 즉시값 음수 방지

    # imm[11:5], imm[4:0]
    result = 0
    result |= (imm >> 5) << 25
    result |= rs2 << 20
    result |= rs1 << 15
    result |= funct3 << 12
    result |= (imm & 31) << 7
    result |= 0b0100011 # opcode
    return result


def convert_B(line) :
    # imm[12|10:5] + rs2(5) + rs1(5) + funct3(3) + imm[4:1|11] + opcode(7)

    rs1 = line[1]
    rs2 = line[2]
    imm = line[3]
    funct3 = line[4]
    imm = imm & 0x1fff # 즉시값 음수 방지

    result = 0
    result |= ((imm >> 12) & 1) << 31
    result |= ((imm >> 5) & 63) << 25
    result |= rs2 << 20
    result |= rs1 << 15
    result |= funct3 << 12
    result |= ((imm >> 1) & 15) << 8
    result |= ((imm >> 11) & 1) << 7
    result |= 0b1100011 # opcode
    return result


def convert_U(line) :
    # imm[31:12] + rd + opcode(7)

    rd = line[1]
    imm = line[2]
    opcode = line[3]
    imm = imm & 0xfffff # 즉시값 음수 방지

    result = 0
    result |= imm << 12
    result |= rd << 7
    result |= opcode
    return result


def convert_J(line) :
    # imm[20|10:1|11|19:12] + rd + opcode(7)

    rd = line[1]
    imm = line[2]
    imm = imm & 0x1fffff # 즉시값 음수 방지

    result = 0
    result |= ((imm >> 20) & 1) << 31
    result |= ((imm >> 1) & 0x3ff) << 21
    result |= ((imm >> 11) & 1) << 20
    result |= ((imm >> 12) & 0xff) << 12
    result |= rd << 7
    result |= 0b1101111 # opcode
    return result


def convert_CSR(line) :
    # csr(11) + rs1(5) + funct3(3) + rd(5) + opcode(7)
    
    rd = line[1]
    csr = line[2]
    rs1 = line[3]
    funct3 = line[4]

    result = 0
    result |= csr << 20
    result |= rs1 << 15
    result |= funct3 << 12
    result |= rd << 7
    result |= 0b1110011 # opcode
    return result


def convert_byte(line) :
    if line[0] == "R" :
        return convert_R(line)

    elif line[0] == "I" :
        return convert_I(line)

    elif line[0] == "S" :
        return convert_S(line)

    elif line[0] == "B" :
        return convert_B(line)

    elif line[0] == "U" :
        return convert_U(line)

    elif line[0] == "J" :
        return convert_J(line)

    elif line[0] == "raw" :
        return line[1]

    elif line[0] == "CSR" :
        return convert_CSR(line)

    else :
        raise ValueError(f"Parse Error: 정의되지 않은 포맷 { line[0] }")


def make(f, parsed) :
    for p in parsed :
        if p[0] == "raw" : f.write(p[1])
        else : f.write(convert_byte(p).to_bytes(4, byteorder="little"))
