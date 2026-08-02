import os
import qrcode
from qrcode.image.svg import SvgImage
from PIL import Image

def generate_session_qr(session_token, base_url="http://127.0.0.1:5000", output_folder="static/qr"):
    """
    Generates high-quality PNG and SVG QR codes for a session URL.
    Returns relative filepath of the PNG QR code.
    """
    os.makedirs(output_folder, exist_ok=True)
    
    session_url = f"{base_url.rstrip('/')}/participant/session/{session_token}"
    
    # 1. Generate PNG QR Code with branded blue colors
    qr_png = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=3,
    )
    qr_png.add_data(session_url)
    qr_png.make(fit=True)
    
    # Branded primary blue color #2563EB and clean white background
    img_png = qr_png.make_image(fill_color="#2563EB", back_color="white").convert('RGB')
    
    png_filename = f"qr_{session_token}.png"
    png_filepath = os.path.join(output_folder, png_filename)
    img_png.save(png_filepath, quality=95)
    
    # 2. Generate SVG QR Code
    qr_svg = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=3,
        image_factory=SvgImage
    )
    qr_svg.add_data(session_url)
    qr_svg.make(fit=True)
    
    svg_filename = f"qr_{session_token}.svg"
    svg_filepath = os.path.join(output_folder, svg_filename)
    img_svg = qr_svg.make_image()
    img_svg.save(svg_filepath)
    
    relative_png_path = f"qr/{png_filename}"
    return relative_png_path

def get_qr_data_uri(session_token, base_url="http://127.0.0.1:5000"):
    """
    Generates inline base64 Data URI for QR code (Vercel Serverless Compatible).
    """
    import io
    import base64
    session_url = f"{base_url.rstrip('/')}/participant/session/{session_token}"
    qr_png = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=3,
    )
    qr_png.add_data(session_url)
    qr_png.make(fit=True)
    img_png = qr_png.make_image(fill_color="#2563EB", back_color="white").convert('RGB')
    
    buffered = io.BytesIO()
    img_png.save(buffered, format="PNG")
    img_str = base64.b64encode(buffered.getvalue()).decode('utf-8')
    return f"data:image/png;base64,{img_str}"

