from flask import Flask, render_template, request, send_file, jsonify
from PIL import Image
import io

app = Flask(__name__)

EOF_MARKER = '1111111111111110'


# 🔐 ENCODE
def encode_text_into_image(image, text, password):
    image = image.convert("RGB")   # ✅ FIX 1 (VERY IMPORTANT)

    encoded = image.copy()
    index = 0

    full_text = password + "||" + text
    binary_text = ''.join(format(ord(c), '08b') for c in full_text) + EOF_MARKER

    # ✅ FIX 2 (capacity check)
    if len(binary_text) > image.width * image.height:
        raise ValueError("Text too large for image")

    for y in range(image.height):
        for x in range(image.width):
            if index < len(binary_text):
                r, g, b = encoded.getpixel((x, y))

                r = (r & ~1) | int(binary_text[index])

                encoded.putpixel((x, y), (r, g, b))
                index += 1

    return encoded


# 🔓 DECODE
def decode_text_from_image(image, password):
    image = image.convert("RGB")   # ✅ FIX 3

    binary_data = ''

    for y in range(image.height):
        for x in range(image.width):
            r, g, b = image.getpixel((x, y))
            binary_data += str(r & 1)

    eof_index = binary_data.find(EOF_MARKER)
    if eof_index == -1:
        return None

    encoded_bits = binary_data[:eof_index]

    if len(encoded_bits) % 8 != 0:
        return None

    chars = [encoded_bits[i:i+8] for i in range(0, len(encoded_bits), 8)]

    try:
        decoded_text = ''.join(chr(int(byte, 2)) for byte in chars)
    except:
        return None

    if "||" not in decoded_text:
        return None

    stored_password, actual_text = decoded_text.split("||", 1)

    if stored_password != password:
        return "WRONG_PASSWORD"

    return actual_text.strip()


# 🌐 ROUTES
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/encrypt', methods=['POST'])
def encrypt():
    try:
        image = request.files['image']
        text = request.form['text']
        password = request.form['password']

        img = Image.open(image)

        encoded_img = encode_text_into_image(img, text, password)

        img_io = io.BytesIO()
        encoded_img.save(img_io, 'PNG')
        img_io.seek(0)

        return send_file(
            img_io,
            mimetype='image/png',
            as_attachment=True,
            download_name='encoded_image.png'
        )

    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    except Exception as e:
        return jsonify({"error": "Encryption Failed"}), 500


@app.route('/decrypt', methods=['POST'])
def decrypt():
    try:
        image = request.files['image']
        password = request.form['password']

        img = Image.open(image)

        text = decode_text_from_image(img, password)

        if text == "WRONG_PASSWORD":
            return jsonify({"error": "Incorrect Password"}), 200

        if text is None or text == "":
            return jsonify({"error": "Invalid Image or No Hidden Data"}), 200

        return jsonify({"decoded_text": text})

    except Exception:
        return jsonify({"error": "Invalid Image"}), 400


import os

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 5000)))
    app.run(debug=True)