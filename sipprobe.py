import random
import socket
import sys

# network check for phone calls: SIP OPTIONS to the carrier over UDP and TCP, then a STUN request
host = sys.argv[1]
port = 5060
ip = socket.gethostbyname(host)
print(f"{host} -> {ip}")


def options(local_ip, local_port, transport):
    branch = "z9hG4bK" + "".join(random.choices("abcdef0123456789", k=12))
    return (
        f"OPTIONS sip:{host} SIP/2.0\r\n"
        f"Via: SIP/2.0/{transport} {local_ip}:{local_port};branch={branch};rport\r\n"
        f"Max-Forwards: 70\r\n"
        f"From: <sip:probe@{local_ip}>;tag={random.randint(10**6, 10**7)}\r\n"
        f"To: <sip:{host}>\r\n"
        f"Call-ID: {random.randint(10**9, 10**10)}@{local_ip}\r\n"
        f"CSeq: 1 OPTIONS\r\n"
        f"Contact: <sip:probe@{local_ip}:{local_port}>\r\n"
        f"Content-Length: 0\r\n\r\n"
    ).encode()


udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp.settimeout(6)
udp.connect((ip, port))
local_ip, local_port = udp.getsockname()
udp.send(options(local_ip, local_port, "UDP"))
try:
    data, src = udp.recvfrom(4096)
    print("UDP reply:", data.split(b"\r\n")[0].decode(errors="replace"), "from", src)
except socket.timeout:
    print("UDP: no reply in 6s")

try:
    tcp = socket.create_connection((ip, port), timeout=6)
    local_ip, local_port = tcp.getsockname()
    tcp.send(options(local_ip, local_port, "TCP"))
    tcp.settimeout(6)
    data = tcp.recv(4096)
    print("TCP reply:", data.split(b"\r\n")[0].decode(errors="replace") if data else "connection closed, no data")
except Exception as error:
    print("TCP:", type(error).__name__, error)

# general outbound UDP: a STUN request shows whether UDP leaves the VM and which public IP it leaves from
import os
import struct

stun = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
stun.settimeout(5)
txn = os.urandom(12)
try:
    stun.sendto(struct.pack("!HHI", 1, 0, 0x2112A442) + txn, (socket.gethostbyname("stun.l.google.com"), 19302))
    data, _ = stun.recvfrom(2048)
    pos = 20
    while pos + 4 <= len(data):
        kind, size = struct.unpack("!HH", data[pos:pos + 4])
        if kind == 0x0020:
            port = struct.unpack("!H", data[pos + 6:pos + 8])[0] ^ 0x2112
            addr = socket.inet_ntoa(struct.pack("!I", struct.unpack("!I", data[pos + 8:pos + 12])[0] ^ 0x2112A442))
            print(f"STUN (UDP 19302): works, public IP seen as {addr}")
            break
        pos += 4 + size + (-size % 4)
except socket.timeout:
    print("STUN (UDP 19302): no reply in 5s")
