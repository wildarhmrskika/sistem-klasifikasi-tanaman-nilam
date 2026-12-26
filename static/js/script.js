const uploadArea = document.getElementById('upload-area');
const fileInput = document.getElementById('file-input');
const btnIdentify = document.getElementById('btn-identify');

const uploadPlaceholder = document.getElementById('upload-placeholder');
const uploadThumb = document.getElementById('upload-thumb');
const thumbImg = document.getElementById('thumb-img');
const thumbMeta = document.getElementById('thumb-meta');
const thumbName = document.getElementById('thumb-name');

const lightbox = document.getElementById('lightbox');
const lightboxImg = document.getElementById('lightbox-img');
const cropModal = document.getElementById('crop-modal');
const cropCanvas = document.getElementById('crop-canvas');
const cropContext = cropCanvas.getContext('2d');

const views = {
    empty: document.getElementById('view-empty'),
    preview: document.getElementById('view-preview'),
    loading: document.getElementById('view-loading'),
    result: document.getElementById('view-result')
};

let currentFile = null;
let typingTimeout = null;
let cropImage = null;
let cropImageBounds = null;
let cropSelection = null;
let cropStart = null;
let isSelectingCrop = false;

function setRightView(viewName) {
    clearTimeout(typingTimeout);
    btnIdentify.classList.toggle('hidden', viewName === 'result');
    Object.values(views).forEach(v => v.classList.add('hidden'));
    views[viewName].classList.remove('hidden');
}

// Kalau sudah ada gambar, klik area = perbesar. Kalau belum, buka file picker.
uploadArea.addEventListener('click', (event) => {
    if (event.target === fileInput) return;
    if (currentFile) {
        openLightbox();
    } else {
        fileInput.click();
    }
});

document.getElementById('btn-upload-new').addEventListener('click', () => {
    fileInput.value = '';
    fileInput.click();
});

['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    uploadArea.addEventListener(eventName, preventDefaults, false);
});
function preventDefaults(e) { e.preventDefault(); e.stopPropagation(); }

['dragenter', 'dragover'].forEach(eventName => {
    uploadArea.addEventListener(eventName, () => uploadArea.classList.add('dragover'));
});
['dragleave', 'drop'].forEach(eventName => {
    uploadArea.addEventListener(eventName, () => uploadArea.classList.remove('dragover'));
});

uploadArea.addEventListener('drop', (e) => {
    if (e.dataTransfer.files.length) {
        fileInput.files = e.dataTransfer.files;
        handleFileSelect();
    }
});

fileInput.addEventListener('change', handleFileSelect);

function handleFileSelect() {
    if (fileInput.files && fileInput.files[0]) {
        const selectedFile = fileInput.files[0];
        const allowedTypes = ['image/jpeg', 'image/png'];

        if (!allowedTypes.includes(selectedFile.type)) {
            resetUpload();
            alert('Harap unggah file gambar (JPG, PNG).');
            return;
        }

        setSelectedFile(selectedFile);
    }
}

function setSelectedFile(file) {
    currentFile = file;
    btnIdentify.disabled = true;
    document.getElementById('file-name').innerText = file.name;
    thumbName.innerText = file.name;

    const reader = new FileReader();
    reader.onload = function (e) {
        if (currentFile !== file) return;
        document.getElementById('image-preview').src = e.target.result;
        thumbImg.src = e.target.result;
        uploadPlaceholder.classList.add('hidden');
        uploadThumb.classList.remove('hidden');
        thumbMeta.classList.remove('hidden');
        uploadArea.classList.add('has-file');
        setRightView('preview');
        btnIdentify.disabled = false;
    };
    reader.readAsDataURL(file);
}

function openLightbox() {
    if (!thumbImg.src) return;
    lightboxImg.src = thumbImg.src;
    lightbox.classList.remove('hidden');
    document.body.style.overflow = 'hidden';
}

function closeLightbox() {
    lightbox.classList.add('hidden');
    lightboxImg.src = '';
    document.body.style.overflow = '';
}

// Tutup lightbox: klik backdrop, tombol X, atau Escape
lightbox.addEventListener('click', closeLightbox);
document.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    if (!cropModal.classList.contains('hidden')) closeCropper();
    else if (!lightbox.classList.contains('hidden')) closeLightbox();
});

function openCropper() {
    if (!currentFile) return;
    const image = new Image();
    image.onload = () => {
        cropImage = image;
        const scale = Math.min(cropCanvas.width / image.naturalWidth, cropCanvas.height / image.naturalHeight);
        const width = image.naturalWidth * scale;
        const height = image.naturalHeight * scale;
        cropImageBounds = {
            x: (cropCanvas.width - width) / 2,
            y: (cropCanvas.height - height) / 2,
            width,
            height,
            scale
        };
        const selectionSize = Math.min(width, height) * 0.72;
        cropSelection = {
            x: cropImageBounds.x + (width - selectionSize) / 2,
            y: cropImageBounds.y + (height - selectionSize) / 2,
            width: selectionSize,
            height: selectionSize
        };
        drawCropper();
        cropModal.classList.remove('hidden');
        document.body.style.overflow = 'hidden';
        document.getElementById('btn-apply-crop').focus();
    };
    image.src = thumbImg.src;
}

function closeCropper() {
    cropModal.classList.add('hidden');
    cropImage = null;
    cropSelection = null;
    cropStart = null;
    isSelectingCrop = false;
    document.body.style.overflow = '';
}

function canvasPoint(event) {
    const rect = cropCanvas.getBoundingClientRect();
    return {
        x: Math.max(cropImageBounds.x, Math.min(cropImageBounds.x + cropImageBounds.width, (event.clientX - rect.left) * cropCanvas.width / rect.width)),
        y: Math.max(cropImageBounds.y, Math.min(cropImageBounds.y + cropImageBounds.height, (event.clientY - rect.top) * cropCanvas.height / rect.height))
    };
}

function drawCropper() {
    if (!cropImage || !cropSelection) return;
    cropContext.clearRect(0, 0, cropCanvas.width, cropCanvas.height);
    cropContext.drawImage(cropImage, cropImageBounds.x, cropImageBounds.y, cropImageBounds.width, cropImageBounds.height);
    cropContext.fillStyle = 'rgba(15, 23, 42, 0.58)';
    cropContext.fillRect(0, 0, cropCanvas.width, cropCanvas.height);
    cropContext.save();
    cropContext.beginPath();
    cropContext.rect(cropSelection.x, cropSelection.y, cropSelection.width, cropSelection.height);
    cropContext.clip();
    cropContext.drawImage(cropImage, cropImageBounds.x, cropImageBounds.y, cropImageBounds.width, cropImageBounds.height);
    cropContext.restore();
    cropContext.strokeStyle = '#4caf50';
    cropContext.lineWidth = 3;
    cropContext.strokeRect(cropSelection.x, cropSelection.y, cropSelection.width, cropSelection.height);
}

cropCanvas.addEventListener('pointerdown', (event) => {
    if (!cropImageBounds) return;
    cropStart = canvasPoint(event);
    cropSelection = { x: cropStart.x, y: cropStart.y, width: 0, height: 0 };
    isSelectingCrop = true;
    cropCanvas.setPointerCapture(event.pointerId);
});

cropCanvas.addEventListener('pointermove', (event) => {
    if (!isSelectingCrop) return;
    const point = canvasPoint(event);
    cropSelection = {
        x: Math.min(cropStart.x, point.x),
        y: Math.min(cropStart.y, point.y),
        width: Math.abs(point.x - cropStart.x),
        height: Math.abs(point.y - cropStart.y)
    };
    drawCropper();
});

cropCanvas.addEventListener('pointerup', () => {
    isSelectingCrop = false;
    if (cropSelection.width < 20 || cropSelection.height < 20) {
        const size = Math.min(cropImageBounds.width, cropImageBounds.height) * 0.72;
        cropSelection = {
            x: cropImageBounds.x + (cropImageBounds.width - size) / 2,
            y: cropImageBounds.y + (cropImageBounds.height - size) / 2,
            width: size,
            height: size
        };
        drawCropper();
    }
});

function applyCrop() {
    if (!cropImage || !cropSelection || cropSelection.width < 20 || cropSelection.height < 20) return;
    const sourceX = (cropSelection.x - cropImageBounds.x) / cropImageBounds.scale;
    const sourceY = (cropSelection.y - cropImageBounds.y) / cropImageBounds.scale;
    const sourceWidth = cropSelection.width / cropImageBounds.scale;
    const sourceHeight = cropSelection.height / cropImageBounds.scale;
    const output = document.createElement('canvas');
    output.width = Math.max(1, Math.round(sourceWidth));
    output.height = Math.max(1, Math.round(sourceHeight));
    output.getContext('2d').drawImage(cropImage, sourceX, sourceY, sourceWidth, sourceHeight, 0, 0, output.width, output.height);

    const outputType = currentFile.type === 'image/png' ? 'image/png' : 'image/jpeg';
    output.toBlob((blob) => {
        if (!blob) return;
        const extension = outputType === 'image/png' ? 'png' : 'jpg';
        const baseName = currentFile.name.replace(/\.[^.]+$/, '');
        setSelectedFile(new File([blob], `${baseName}-potong.${extension}`, { type: outputType }));
        closeCropper();
    }, outputType, 0.92);
}

function deleteFile() {
    resetUpload();
}

function resetUpload() {
    closeLightbox();
    fileInput.value = '';
    currentFile = null;
    document.getElementById('image-preview').src = '';
    btnIdentify.disabled = true;

    thumbImg.src = '';
    thumbName.innerText = '';
    uploadThumb.classList.add('hidden');
    thumbMeta.classList.add('hidden');
    uploadPlaceholder.classList.remove('hidden');
    uploadArea.classList.remove('has-file');

    document.getElementById('ai-text').innerHTML = '';
    document.getElementById('typing-cursor').classList.remove('hidden');

    setRightView('empty');
}

// AI Analysis - kirim gambar ke backend Flask (/predict) yang menjalankan model MobileNetV2+CLAHE
function startDetection() {
    if (!currentFile || btnIdentify.disabled) return;
    const analyzedFile = currentFile;
    setRightView('loading');
    btnIdentify.disabled = true; // prevent double clicks

    const formData = new FormData();
    formData.append('image', analyzedFile);

    fetch('/predict', { method: 'POST', body: formData })
        .then(res => res.json().then(data => ({ ok: res.ok, data })))
        .then(({ ok, data }) => {
            if (currentFile !== analyzedFile) return;
            if (!ok) {
                alert(data.error || 'Terjadi kesalahan saat memproses gambar.');
                setRightView('preview');
                btnIdentify.disabled = false;
                return;
            }
            renderResult(data);
        })
        .catch(() => {
            if (currentFile !== analyzedFile) return;
            alert('Gagal terhubung ke server. Pastikan server Flask sedang berjalan.');
            setRightView('preview');
            btnIdentify.disabled = false;
        });
}

// Metadata tampilan per label, urutan/nama harus sama dengan CLASS_NAMES di controllers/prediction_controller.py
const labelMeta = {
    daun_sehat: {
        statusClass: 'alert-success',
        title: 'Daun Sehat',
        desc: 'Tidak ditemukan indikasi gejala penyakit pada daun nilam.',
        ai: 'Kondisi daun nilam relatif sehat dan tidak menunjukkan ciri visual penyakit yang dikenali sistem.\n\nSaran Penanganan:\n1. Lakukan pemeliharaan tanaman secara rutin.\n2. Gunakan bibit nilam yang sehat.\n3. Perhatikan kebutuhan air dan unsur hara tanaman.\n4. Lakukan pemantauan secara berkala untuk mencegah serangan penyakit.'
    },

    bercak_daun: {
        statusClass: 'alert-error',
        title: 'Penyakit Bercak Daun',
        desc: 'Terdeteksi bintik-bintik berwarna cokelat pada bagian tepi atau ujung helaian daun akibat infeksi Cercospora sp.',
        ai: 'Gejala bercak daun ditandai dengan bintik-bintik cokelat yang dapat membesar secara tidak beraturan, menyatu, dan menutupi permukaan daun hingga menyebabkan daun mengering.\n\nSaran Penanganan:\n1. Pantau perkembangan bercak pada daun yang terinfeksi.\n2. Jaga kondisi lingkungan pertanaman agar tidak terlalu lembap.\n3. Apabila serangan berpotensi menimbulkan kerusakan parah, gunakan fungisida berbahan aktif difenokonazol.'
    },

    budok_daun: {
        statusClass: 'alert-warning',
        title: 'Penyakit Budok Daun',
        desc: 'Terdeteksi pembentukan kutil atau pembengkakan pada jaringan daun dan bagian tanaman lainnya.',
        ai: 'Penyakit budok ditandai dengan terbentuknya kutil pada jaringan tanaman, pemendekan tunas, serta pertumbuhan tunas yang kerdil (roset).\n\nSaran Penanganan:\n1. Gunakan bibit atau bahan tanaman yang sehat dan bebas penyakit.\n2. Perbaiki drainase untuk mencegah genangan air di sekitar tanaman.\n3. Bersihkan sisa-sisa tanaman nilam sebelum penanaman.\n4. Cabut dan musnahkan tanaman yang terserang penyakit.\n5. Lakukan pengendalian menggunakan fungisida sesuai petunjuk penggunaannya.'
    },

    kuning_merah_daun: {
        statusClass: 'alert-warning',
        title: 'Penyakit Daun Kuning/Merah',
        desc: 'Terdeteksi perubahan warna daun menjadi kuning (klorosis) atau kemerahan akibat gangguan pada perakaran.',
        ai: 'Perubahan warna daun menjadi kuning atau kemerahan dapat berkaitan dengan serangan nematoda yang merusak akar sehingga penyerapan air dan unsur hara terganggu. Gejala juga dapat disertai pertumbuhan tanaman yang terhambat.\n\nSaran Penanganan:\n1. Gunakan varietas nilam yang toleran terhadap serangan nematoda.\n2. Manfaatkan agen hayati untuk membantu mengendalikan populasi nematoda.\n3. Perbaiki kesuburan tanah dengan pemberian pupuk organik dan dolomit sesuai kebutuhan.\n4. Gunakan mulsa untuk membantu menekan perkembangan nematoda.\n5. Lakukan pengendalian menggunakan pestisida nabati, seperti bungkil jarak atau tepung biji mimba.'
    },

    mosaik_daun: {
        statusClass: 'alert-error',
        title: 'Penyakit Mosaik Daun',
        desc: 'Terdeteksi pola perubahan warna kekuningan atau mosaik pada permukaan daun akibat infeksi virus.',
        ai: 'Penyakit mosaik pada tanaman nilam berkaitan dengan infeksi virus Potyvirus. Penyebarannya dapat dibantu oleh serangga vektor Aphis gossypii.\n\nSaran Penanganan:\n1. Gunakan bibit tanaman yang sehat dan bebas virus.\n2. Kendalikan serangga vektor Aphis gossypii yang membantu penyebaran virus.\n3. Gunakan insektisida nabati berbahan mimba dan rerak untuk membantu mengendalikan serangga vektor.\n4. Hindari keberadaan tanaman inang alternatif serangga vektor di sekitar kebun.\n5. Manfaatkan musuh alami kutu untuk membantu mengendalikan populasi serangga vektor.'
    },

    bukan_daun_nilam: {
        statusClass: 'alert-warning',
        title: 'Gambar Tidak Dikenali',
        desc: 'Penyakit Tidak Terdeteksi.',
        ai: 'Sistem tidak dapat mengidentifikasi gambar sebagai salah satu kelas yang tersedia. Pastikan gambar yang diunggah merupakan daun nilam dan memiliki kualitas yang jelas.\n\nSilakan unggah kembali gambar daun nilam yang sesuai agar sistem dapat melakukan proses identifikasi.',
        button: 'Coba Lagi'
    }
};

function renderResult(data) {
    setRightView('result');

    const errBox = document.getElementById('result-error');
    const sucBox = document.getElementById('result-success');

    if (!data.is_leaf) {
        errBox.classList.remove('hidden');
        sucBox.classList.add('hidden');
        btnIdentify.disabled = false; // Allow trying again
        return;
    }

    errBox.classList.add('hidden');
    sucBox.classList.remove('hidden');

    const meta = labelMeta[data.label];
    if (!meta) {
        alert('Server mengembalikan label prediksi yang tidak dikenal.');
        setRightView('preview');
        btnIdentify.disabled = false;
        return;
    }
    const confPct = (data.confidence * 100).toFixed(2);

    // Update UI
    const badge = document.getElementById('result-badge');
    badge.className = `result-header ${meta.statusClass}`;
    document.getElementById('result-title').innerText = meta.title;
    document.getElementById('result-desc').innerText = meta.desc;

    // Icon logic
    const iconWrap = document.getElementById('result-icon-wrap');
    if (meta.statusClass === 'alert-success') {
        iconWrap.innerHTML = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>`;
    } else if (meta.statusClass === 'alert-warning') {
        iconWrap.innerHTML = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>`;
    } else {
        iconWrap.innerHTML = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>`;
    }

    // Confidence
    document.getElementById('conf-val').innerText = confPct.replace('.', ',') + '%';
    const confBar = document.getElementById('conf-bar');
    confBar.style.width = '0%';
    setTimeout(() => {
        confBar.style.width = confPct + '%';
    }, 100);

    // Type AI response
    document.getElementById('ai-text').innerHTML = '';
    document.getElementById('typing-cursor').classList.remove('hidden');
    typingTimeout = setTimeout(() => {
        typeText(meta.ai);
    }, 800);

    btnIdentify.disabled = false;
}

function typeText(text) {
    const textElement = document.getElementById('ai-text');
    const cursor = document.getElementById('typing-cursor');
    let index = 0;

    function typeChar() {
        if (index < text.length) {
            if (text.charAt(index) === '\n') {
                textElement.innerHTML += '<br>';
            } else {
                textElement.innerHTML += text.charAt(index);
            }
            index++;
            typingTimeout = setTimeout(typeChar, 15);
        } else {
            cursor.classList.add('hidden');
        }
    }
    typeChar();
}
