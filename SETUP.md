# Chạy trên máy để phát triển

Cách thường dùng là Docker: xem [README.md](README.md). Trang này dành cho lúc cần
chạy hoặc gỡ lỗi một phần ngay trên máy, không qua container.

## 1. AI service
- **Python**: Phiên bản 3.10 hoặc 3.11.
- **Tesseract OCR (Kèm tiếng Việt `vie`)**:
  - **Windows**: Tải từ [UB-Mannheim Tesseract](https://github.com/UB-Mannheim/tesseract/wiki), cài đặt vào `C:\Program Files\Tesseract-OCR` và thêm vào biến môi trường `PATH`. Tải thêm `vie.traineddata` đặt vào thư mục `tessdata`.
  - **macOS**: `brew install tesseract tesseract-lang`
  - **Ubuntu**: `sudo apt-get install tesseract-ocr tesseract-ocr-vie`
- **Poppler Utilities**:
  - **Windows**: Tải bản Release tại [Poppler for Windows](https://github.com/oschwartz10612/poppler-windows/releases/) và thêm `bin` vào `PATH`.
  - **macOS**: `brew install poppler`
  - **Ubuntu**: `sudo apt-get install poppler-utils`

### Thư viện Python
```bash
cd ai-service
python -m venv venv

# Kích hoạt venv (Windows):
.\venv\Scripts\activate
# Kích hoạt venv (Linux/macOS):
source venv/bin/activate

pip install -r requirements.txt
```

## 2. Các service Java
- **JDK**: Eclipse Temurin hoặc OpenJDK 17+.
- **Maven**: Maven 3.9+ (hoặc dùng `./mvnw`).
```bash
cd backend
./mvnw clean test                       # mọi module
./mvnw -pl document-service -am test    # một service và thư viện nó dùng
# Test cần PostgreSQL thật: đặt SERVICE_DB_TESTS=true và <SERVICE>_DB_URL (xem .github/workflows/ci.yml)
# Chạy một service trên máy (cần Postgres, RabbitMQ, JWT_SECRET, <SERVICE>_DB_URL... như trong docker-compose.yml):
./mvnw -pl identity-service -am spring-boot:run
```

## 3. Frontend

```bash
cd frontend
npm ci
npm run dev      # http://localhost:5173, gọi API qua gateway ở http://127.0.0.1:8080
npm test
```

## Sự cố thường gặp

- **Docker Desktop không nhận WSL 2:** mở PowerShell quyền Administrator, chạy `wsl --update`,
  và bật ảo hóa trong BIOS (Intel VT-x hoặc AMD-V).
- **Cổng bị chiếm (5432, 6379, 8080, 8001):** đổi cổng trong `.env`, ví dụ `POSTGRES_PORT=5433`.
- **Lỗi chứng chỉ khi tải thư viện:** xem [certs/README.md](certs/README.md).
