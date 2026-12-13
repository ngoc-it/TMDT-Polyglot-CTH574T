export function renderHero(container, onQuickView) {
    container.innerHTML = `
        <div class="hero-spotlight">
            <div class="row align-items-center">
                <div class="col-lg-7">
                    <span class="hero-tag">Flagship Showcase 2024</span>
                    <h1 class="mb-3">Âm Thanh Đỉnh Cao.<br>Chống Ồn Tuyệt Đối.</h1>
                    <p class="text-slate-300 fs-5 mb-4" style="max-width: 520px; color: #cbd5e1;">
                        Trải nghiệm Sony WH-1000XM5 với bộ xử lý chống ồn V1 và thời lượng pin 30 giờ. Đặt mua ngay hôm nay với chính sách bảo hành chính hãng.
                    </p>
                    <div class="d-flex gap-3">
                        <button class="btn btn-primary btn-lg fw-bold px-4" id="btn-hero-explore">
                            Khám Phá Ngay
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;

    container.querySelector("#btn-hero-explore").onclick = () => onQuickView(101);
}
