# Giao diện EAKWP

React 19, TypeScript, Ant Design 6, TanStack Query, React Router 7; build bằng Vite,
phục vụ bằng nginx trong Docker.

```bash
npm ci
npm run dev      # http://localhost:5173; /api và /ws chuyển tới gateway ở 127.0.0.1:8080
npm run lint
npm test         # vitest + Testing Library
npm run build    # kiểm tra kiểu rồi build vào dist/
```

`VITE_API_BASE_URL` để trống khi chạy qua proxy của Vite hoặc nginx; chỉ đặt khi gọi thẳng
một gateway ở địa chỉ khác (xem `.env.example`).

## Cấu trúc

| Thư mục | Nội dung |
| --- | --- |
| `src/pages` | Mỗi màn hình một tệp |
| `src/components` | Thành phần theo nhóm chức năng; `ui/` là phần dùng chung |
| `src/api` | Kiểu dữ liệu và lời gọi API, mỗi nhóm endpoint một tệp |
| `src/lib` | Hàm thuần: ngày, quyền, nhãn |
| `src/styles` | Token màu và CSS |

Ai được làm gì nằm ở `src/lib/permissions.ts` (`ROLE_RULES`): định tuyến, thanh bên và các
trang cùng đọc một chỗ. Đây chỉ là phần hiển thị; quyền thật do từng service kiểm tra.
