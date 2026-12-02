import os
import io
import numpy as np
import tensorflow as tf
from flask import Flask, request, jsonify
from flask_cors import CORS  # <-- MODIFIKASI: Ditambahkan dari awal Fase 4
from PIL import Image
from dotenv import load_dotenv
import google.generativeai as genai

# --- 1. INISIALISASI & KONFIGURASI ---

# Muat variabel lingkungan (GEMINI_API_KEY) dari file .env
load_dotenv()

# Inisialisa-si aplikasi Flask
app = Flask(__name__)
CORS(app) # <-- MODIFIKASI: Ditambahkan untuk mengizinkan koneksi frontend

# Konfigurasi API Gemini
try:
    genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
    model_genai = genai.GenerativeModel('gemini-pro')
    print("API Key Gemini berhasil dikonfigurasi.")
except Exception as e:
    print(f"Error konfigurasi Gemini: {e}")
    model_genai = None

# Muat model Machine Learning kita
try:
    # Ganti nama file ini jika nama model Anda berbeda
    model_ml = tf.keras.models.load_model('model_kematangan_pisang.keras')
    print("Model Machine Learning (model_kematangan_pisang.keras) berhasil dimuat.")
except Exception as e:
    print(f"Error memuat model .keras: {e}")
    model_ml = None

# Definisikan kelas kita (HARUS SAMA PERSIS dengan saat training)
CLASSES = ['unripe', 'ripe', 'overripe']
# Definisikan ukuran gambar (HARUS SAMA PERSIS dengan saat training)
IMAGE_SIZE = (224, 224)


# --- 2. FUNGSI HELPER (PEMBANTU) ---

def process_image(image_file):
    """
    Mengambil file gambar, mengubah ukurannya ke IMAGE_SIZE, 
    dan menormalkannya agar siap diprediksi.
    """
    # Buka gambar menggunakan Pillow
    img = Image.open(image_file.stream).convert('RGB')
    
    # Ubah ukuran gambar
    img = img.resize(IMAGE_SIZE)
    
    # Konversi gambar ke array NumPy
    img_array = tf.keras.preprocessing.image.img_to_array(img)
    
    # Normalisasi (scaling 0-255 menjadi 0-1)
    img_array = img_array / 255.0
    
    # Tambahkan dimensi batch (model mengharapkan [1, 224, 224, 3] bukan [224, 224, 3])
    img_array = np.expand_dims(img_array, axis=0)
    
    return img_array

def get_gemini_recipe(label_kematangan_id): # <-- MODIFIKASI: Nama var diubah agar jelas
    """
    Mengambil label prediksi (Bahasa Indonesia) dan meminta resep dari Gemini.
    """
    if model_genai is None:
        return "Error: Layanan AI tidak terkonfigurasi."

    # MODIFIKASI: Prompt diubah untuk menggunakan label Bahasa Indonesia
    prompt = f"""
    Anda adalah seorang Koki AI yang kreatif dan ahli dalam mengolah pisang.
    
    Saya memiliki pisang dengan tingkat kematangan: "{label_kematangan_id}"
    
    Tolong berikan saya 3 ide resep atau cara pengolahan yang paling cocok 
    untuk pisang dengan tingkat kematangan tersebut.
    
    Buat format jawaban Anda sebagai daftar bernomor yang sederhana dan menarik.
    Contoh:
    1. [Nama Resep]: [Deskripsi singkat cara membuat].
    2. [Nama Resep]: [Deskripsi singkat cara membuat].
    3. [Nama Resep]: [Deskripsi singkat cara membuat].
    """
    
    try:
        response = model_genai.generate_content(prompt)
        return response.text
    except Exception as e:
        # Ini adalah tempat error Anda terekam di terminal
        print(f"Error saat memanggil Gemini: {e}") 
        return "Maaf, Koki AI sedang sibuk dan tidak dapat memberikan resep saat ini."


# --- 3. ENDPOINT API UTAMA ---

@app.route('/predict', methods=['POST'])
def predict():
    """
    Endpoint utama yang akan dihubungi oleh website frontend.
    """
    if model_ml is None:
        return jsonify({
            'error': 'Model Machine Learning tidak berhasil dimuat. Periksa server log.'
        }), 500

    # 1. Pastikan ada file yang di-upload
    if 'file' not in request.files:
        return jsonify({'error': 'Tidak ada file yang dikirim'}), 400
    
    file = request.files['file']
    
    # 2. Pastikan file tidak kosong
    if file.filename == '':
        return jsonify({'error': 'File kosong atau tidak valid'}), 400

    try:
        # 3. Proses gambar
        processed_img = process_image(file)
        
        # 4. Lakukan Prediksi Kematangan
        prediction = model_ml.predict(processed_img)
        pred_index = np.argmax(prediction)
        
        # --- MODIFIKASI LOGIKA PENERJEMAHAN DIMULAI ---
        
        # 1. Ambil label bahasa Inggris (asli dari model)
        pred_label_en = CLASSES[pred_index] 
        
        # 2. Buat kamus (dictionary) untuk terjemahan
        label_terjemahan = {
            'unripe': 'Mentah',
            'ripe': 'Matang',
            'overripe': 'Terlalu Matang'
        }
        
        # 3. Terjemahkan labelnya ke Bahasa Indonesia
        # .get() adalah cara aman, jika tidak ketemu, pakai label asli
        pred_label_id = label_terjemahan.get(pred_label_en, pred_label_en)
        
        # --- MODIFIKASI LOGIKA PENERJEMAHAN SELESAI ---
        
        # Ambil probabilitas/keyakinan
        confidence = float(np.max(prediction) * 100)
        
        # Kita cetak keduanya di log untuk debugging
        print(f"Prediksi ML: {pred_label_en} -> {pred_label_id} (Keyakinan: {confidence:.2f}%)")

        # 5. Dapatkan Rekomendasi Resep AI (Kirim label Bahasa Indonesia ke AI)
        rekomendasi_resep = get_gemini_recipe(pred_label_id) # <--- GUNAKAN pred_label_id
        
        print("Menerima rekomendasi dari Gemini.")

        # 6. Kirim hasil lengkap sebagai JSON
        return jsonify({
            'status': 'sukses',
            'kematangan': pred_label_id, # <--- GUNAKAN pred_label_id
            'keyakinan': f"{confidence:.2f}%",
            'rekomendasi_resep': rekomendasi_resep
        })

    except Exception as e:
        print(f"Terjadi error saat prediksi: {e}")
        return jsonify({'error': f'Terjadi kesalahan internal: {e}'}), 500


# --- 4. MENJALANKAN SERVER ---

if __name__ == '__main__':
    # 'debug=True' agar server otomatis restart saat ada perubahan kode
    # Jangan gunakan 'debug=True' saat sudah di-deploy ke publik
    app.run(debug=True)