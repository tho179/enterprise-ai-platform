import { useState } from 'react'
import { DownloadOutlined, FileExcelOutlined } from '@ant-design/icons'
import { Alert, App as AntApp, Button, Modal, Table, Tag, Upload } from 'antd'
import type { TableProps } from 'antd'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { usersApi } from '@/api/users'
import type { ImportResult, ImportRow } from '@/api/users'
import { ROLE_LABELS } from '@/lib/constants'

/** The created accounts as CSV, opened by Excel: the temporary passwords are shown only this once. */
function downloadPasswords(rows: ImportRow[]) {
  const cell = (value: string) => `"${value.replaceAll('"', '""')}"`
  const lines = [['Họ và tên', 'Email', 'Mật khẩu tạm'], ...rows.map((row) => [row.fullName, row.email, row.temporaryPassword ?? ''])]
  const csv = '﻿' + lines.map((line) => line.map(cell).join(',')).join('\r\n')
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url
  link.download = 'mat-khau-tam.csv'
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 10_000)
}

/** Creates many accounts from an Excel file: choose, check every row, then create all or none. */
export function ImportEmployees() {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const [open, setOpen] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<ImportResult | null>(null)

  const run = useMutation({
    mutationFn: ({ chosen, commit }: { chosen: File; commit: boolean }) => usersApi.importExcel(chosen, commit),
    onSuccess: (next) => {
      setResult(next)
      if (next.committed) {
        message.success(`Đã tạo ${next.total} tài khoản.`)
        void queryClient.invalidateQueries({ queryKey: ['users'] })
        void queryClient.invalidateQueries({ queryKey: ['departments'] })
      }
    },
    onError: (error) => {
      setResult(null)
      message.error(error.message)
    },
  })

  const close = () => {
    if (run.isPending) return
    setOpen(false)
    setFile(null)
    setResult(null)
  }

  const columns: TableProps<ImportRow>['columns'] = [
    { title: 'Dòng', dataIndex: 'row', key: 'row', width: 70 },
    {
      title: 'Nhân viên',
      key: 'person',
      render: (_, row) => (
        <div className="table-title-cell">
          <span className="table-title">{row.fullName || '—'}</span>
          <span className="table-sub">{row.email}</span>
        </div>
      ),
    },
    {
      title: 'Vai trò, phòng ban',
      key: 'place',
      render: (_, row) => [row.role ? ROLE_LABELS[row.role] : null, row.department].filter(Boolean).join(' · ') || '—',
    },
    {
      title: result?.committed ? 'Mật khẩu tạm' : 'Kiểm tra',
      key: 'state',
      render: (_, row) =>
        row.temporaryPassword ? (
          <code>{row.temporaryPassword}</code>
        ) : row.errors.length > 0 ? (
          <span style={{ color: 'var(--danger)' }}>{row.errors.join(' ')}</span>
        ) : (
          <Tag color="green">Hợp lệ</Tag>
        ),
    },
  ]

  return (
    <>
      <Button icon={<FileExcelOutlined />} onClick={() => setOpen(true)}>
        Nhập từ Excel
      </Button>
      <Modal
        title="Nhập nhân viên từ Excel"
        open={open}
        onCancel={close}
        width={820}
        footer={
          result?.committed ? (
            <>
              <Button icon={<DownloadOutlined />} onClick={() => downloadPasswords(result.rows)}>
                Tải danh sách mật khẩu tạm
              </Button>
              <Button type="primary" onClick={close}>
                Xong
              </Button>
            </>
          ) : (
            <>
              <Button onClick={close}>Hủy</Button>
              <Button
                type="primary"
                disabled={!file || !result || result.invalid > 0}
                loading={run.isPending}
                onClick={() => file && run.mutate({ chosen: file, commit: true })}
              >
                {result && result.invalid === 0 ? `Tạo ${result.total} tài khoản` : 'Tạo tài khoản'}
              </Button>
            </>
          )
        }
      >
        <div className="stack" style={{ gap: 12 }}>
          {result?.committed ? (
            <Alert
              type="warning"
              showIcon
              title="Mật khẩu tạm chỉ hiện một lần"
              description="Tải danh sách về và gửi riêng cho từng người. Họ phải đổi mật khẩu ở lần đăng nhập đầu."
            />
          ) : (
            <>
              <div className="row row--wrap" style={{ gap: 8 }}>
                <Upload
                  accept=".xlsx"
                  maxCount={1}
                  showUploadList={false}
                  beforeUpload={(chosen) => {
                    setFile(chosen)
                    setResult(null)
                    run.mutate({ chosen, commit: false })
                    return false
                  }}
                >
                  <Button icon={<FileExcelOutlined />} loading={run.isPending && !result}>
                    Chọn tệp .xlsx
                  </Button>
                </Upload>
                <Button icon={<DownloadOutlined />} href="/mau-nhap-nhan-vien.xlsx" download>
                  Tải tệp mẫu
                </Button>
                {file ? <span className="muted text-sm">{file.name}</span> : null}
              </div>
              <span className="muted text-sm">
                Cột bắt buộc: Họ và tên, Email. Cột khác: Vai trò, Phòng ban (mã hoặc tên), Chức vụ, Điện thoại, Email
                quản lý. Mỗi lần tối đa 500 người; có dòng sai thì chưa tài khoản nào được tạo.
              </span>
              {result && result.invalid > 0 ? (
                <Alert type="error" showIcon title={`${result.invalid}/${result.total} dòng cần sửa trong tệp rồi chọn lại`} />
              ) : null}
            </>
          )}
          {result ? (
            <Table<ImportRow>
              rowKey="row"
              size="small"
              columns={columns}
              dataSource={result.rows}
              pagination={{ pageSize: 8, hideOnSinglePage: true, showSizeChanger: false }}
              scroll={{ x: 640 }}
            />
          ) : null}
        </div>
      </Modal>
    </>
  )
}
