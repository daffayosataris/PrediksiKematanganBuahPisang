// Tunggu hingga seluruh halaman HTML dimuat
document.addEventListener("DOMContentLoaded", () => {
    
    // --- LOGIKA BARU UNTUK LANDING PAGE ---
    const ctaButton = document.getElementById('ctaButton');
    const appSection = document.getElementById('app-section');
    const fileNameSpan = document.getElementById('fileName');

    // 1. Saat tombol CTA "Mulai Analisis" diklik
    ctaButton.addEventListener('click', () => {
        // Tampilkan bagian aplikasi
        appSection.style.display = 'block';
        
        // Gulir (scroll) ke bagian aplikasi dengan halus
        appSection.scrollIntoView({ behavior: 'smooth' });
    });
    
    // --- AKHIR LOGIKA BARU ---


    // --- LOGIKA LAMA ANDA UNTUK PREDIKSI (TETAP DI SINI) ---
    
    // Ambil semua elemen penting yang akan kita gunakan
    const fileUpload = document.getElementById('fileUpload');
    const imagePreview = document.getElementById('imagePreview');
    const predictButton = document.getElementById('predictButton');
    const loader = document.getElementById('loader');
    const resultArea = document.getElementById('resultArea');
    
    // Elemen untuk menampilkan hasil
    const resultLabel = document.getElementById('resultLabel');
    const resultConfidence = document.getElementById('resultConfidence');
    const resultRecipe = document.getElementById('resultRecipe');
    
    let uploadedFile = null; // Variabel untuk menyimpan file yang diunggah

    // 2. Saat pengguna memilih file
    fileUpload.addEventListener('change', (event) => {
        const file = event.target.files[0];
        if (file) {
            uploadedFile = file; // Simpan file
            
            // Tampilkan pratinjau gambar
            const reader = new FileReader();
            reader.onload = (e) => {
                imagePreview.src = e.target.result;
                imagePreview.style.display = 'block'; // Tampilkan elemen <img>
            };
            reader.readAsDataURL(file);
            
            fileNameSpan.textContent = file.name; // Tampilkan nama file
            predictButton.disabled = false; // Aktifkan tombol "Prediksi"
            resultArea.style.display = 'none'; // Sembunyikan hasil lama (jika ada)
        }
    });

    // 3. Saat pengguna menekan tombol "Prediksi"
    predictButton.addEventListener('click', async () => {
        if (!uploadedFile) {
            alert("Silakan pilih gambar terlebih dahulu.");
            return;
        }

        // Tampilkan loading, sembunyikan hasil lama
        loader.style.display = 'block';
        resultArea.style.display = 'none';
        predictButton.disabled = true; // Nonaktifkan tombol selama proses

        // Buat objek FormData untuk mengirim file
        const formData = new FormData();
        formData.append('file', uploadedFile);

        try {
            // 4. Kirim data ke server backend (Flask) kita
            const response = await fetch('http://127.0.0.1:5000/predict', {
                method: 'POST',
                body: formData,
            });

            // Ubah respons server dari text (JSON) menjadi objek JavaScript
            const data = await response.json();

            if (data.error) {
                // Jika server mengirimkan error
                throw new Error(data.error);
            }

            // 5. Tampilkan hasil jika sukses
            resultLabel.textContent = data.kematangan;
            resultConfidence.textContent = data.keyakinan;
            // Ganti '\n' (newline dari AI) menjadi tag <br> agar rapi di HTML
            resultRecipe.innerHTML = data.rekomendasi_resep.replace(/\n/g, '<br>');

            // Tampilkan area hasil
            resultArea.style.display = 'block';

        } catch (error) {
            // Tangani jika terjadi error
            console.error('Error saat prediksi:', error);
            alert('Terjadi kesalahan saat mencoba prediksi. Silakan coba lagi. \nError: ' + error.message);
        } finally {
            // 6. Apapun hasilnya (sukses atau gagal), lakukan ini:
            loader.style.display = 'none'; // Sembunyikan loading
            predictButton.disabled = false; // Aktifkan kembali tombolnya
        }
    });
});