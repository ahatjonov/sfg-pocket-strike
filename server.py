import asyncio
import base64
import hashlib
import json
import os
import socket
import struct

PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CLIENTS = {}  # writer -> {"id": str, "state": dict}
NEXT_ID = 1


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "192.168.43.1"


def build_ws_frame(message: str) -> bytes:
    data = message.encode("utf-8")
    length = len(data)
    header = bytearray([0x81])
    if length < 126:
        header.append(length)
    elif length < 65536:
        header.append(126)
        header.extend(struct.pack("!H", length))
    else:
        header.append(127)
        header.extend(struct.pack("!Q", length))
    return bytes(header) + data


async def broadcast(message: str, exclude_writer=None):
    frame = build_ws_frame(message)
    dead = []
    for writer in list(CLIENTS.keys()):
        if writer is exclude_writer:
            continue
        try:
            writer.write(frame)
            await writer.drain()
        except Exception:
            dead.append(writer)
    for w in dead:
        await remove_client(w)


async def remove_client(writer):
    info = CLIENTS.pop(writer, None)
    try:
        writer.close()
    except Exception:
        pass
    if info:
        await broadcast(json.dumps({"type": "leave", "id": info["id"]}))


async def read_ws_frame(reader: asyncio.StreamReader):
    header = await reader.readexactly(2)
    b1, b2 = header[0], header[1]
    opcode = b1 & 0x0F
    masked = (b2 & 0x80) != 0
    length = b2 & 0x7F

    if length == 126:
        ext = await reader.readexactly(2)
        length = struct.unpack("!H", ext)[0]
    elif length == 127:
        ext = await reader.readexactly(8)
        length = struct.unpack("!Q", ext)[0]

    mask_key = await reader.readexactly(4) if masked else b""
    payload = await reader.readexactly(length) if length > 0 else b""

    if masked and length > 0:
        payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))

    return opcode, payload


async def handle_websocket(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    global NEXT_ID
    player_id = f"p_{NEXT_ID}"
    NEXT_ID += 1
    CLIENTS[writer] = {"id": player_id, "state": None}

    # Yangi ulangan o'yinchiga ID va mavjud o'yinchilarni yuborish
    existing = [c["state"] for c in CLIENTS.values() if c["state"] is not None]
    welcome = json.dumps({"type": "welcome", "id": player_id, "players": existing})
    writer.write(build_ws_frame(welcome))
    await writer.drain()

    try:
        while True:
            opcode, payload = await read_ws_frame(reader)
            if opcode == 8:  # Close
                break
            elif opcode == 9:  # Ping -> Pong
                writer.write(bytes([0x8A, 0x00]))
                await writer.drain()
            elif opcode == 1:  # Text JSON
                text = payload.decode("utf-8", errors="ignore")
                try:
                    data = json.loads(text)
                except json.JSONDecodeError:
                    continue

                data["id"] = player_id
                msg_type = data.get("type")

                if msg_type == "state":
                    CLIENTS[writer]["state"] = data
                    await broadcast(json.dumps(data), exclude_writer=writer)
                elif msg_type in ("shoot", "hit", "chat", "kill"):
                    await broadcast(json.dumps(data), exclude_writer=writer)
    except (asyncio.IncompleteReadError, ConnectionResetError, BrokenPipeError):
        pass
    finally:
        await remove_client(writer)


async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    try:
        raw_headers = await reader.readuntil(b"\r\n\r\n")
    except Exception:
        writer.close()
        return

    lines = raw_headers.decode("utf-8", errors="ignore").split("\r\n")
    request_line = lines[0].split(" ")
    if len(request_line) < 2:
        writer.close()
        return

    path = request_line[1].split("?")[0]
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()

    # WebSocket ulanishini tekshirish
    if headers.get("upgrade", "").lower() == "websocket":
        ws_key = headers.get("sec-websocket-key", "")
        magic = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
        accept = base64.b64encode(hashlib.sha1((ws_key + magic).encode()).digest()).decode()
        handshake = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept}\r\n\r\n"
        )
        writer.write(handshake.encode("utf-8"))
        await writer.drain()
        await handle_websocket(reader, writer)
        return

    # Oddiy HTTP fayllarni berish
    file_map = {
        "/": ("index.html", "text/html; charset=utf-8"),
        "/index.html": ("index.html", "text/html; charset=utf-8"),
        "/game.js": ("game.js", "application/javascript; charset=utf-8"),
    }

    if path in file_map:
        filename, content_type = file_map[path]
        filepath = os.path.join(BASE_DIR, filename)
        if os.path.exists(filepath):
            with open(filepath, "rb") as f:
                body = f.read()
            resp = (
                f"HTTP/1.1 200 OK\r\n"
                f"Content-Type: {content_type}\r\n"
                f"Content-Length: {len(body)}\r\n"
                f"Cache-Control: no-cache\r\n\r\n"
            ).encode("utf-8") + body
            writer.write(resp)
            await writer.drain()
            writer.close()
            return

    not_found = b"HTTP/1.1 404 Not Found\r\nContent-Length: 9\r\n\r\nNot Found"
    writer.write(not_found)
    await writer.drain()
    writer.close()


async def main():
    ip = get_local_ip()
    server = await asyncio.start_server(handle_client, "0.0.0.0", PORT)
    print("=" * 48)
    print("  SFG: POCKET STRIKE LAN SERVER ISHGA TUSHDI!")
    print("=" * 48)
    print(f"  Do'stlar ulanishi uchun brauzer manzili:")
    print(f"  -->  http://{ip}:{PORT}")
    print(f"  (Agar Hotspot bo'lsa: http://192.168.43.1:{PORT})")
    print("=" * 48)
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServer to'xtatildi.")

