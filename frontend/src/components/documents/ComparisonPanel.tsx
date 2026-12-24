import { useState } from 'react'
import { Alert, App as AntApp, Button, Popconfirm, Radio, Skeleton, Space, Table, Tag } from 'antd'
import type { TableProps } from 'antd'
import { ReloadOutlined } from '@ant-design/icons'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { documentsApi } from '@/api/documents'
import type { ComparisonChanges, VersionComparison, VersionRelation } from '@/api/types'
import { formatDateTime } from '@/lib/dates'
import { RELATION_LABELS, VERDICT_COLORS, VERDICT_LABELS } from '@/lib/constants'

interface ComparisonPanelProps {
  versionId: string
  /** The choice was saved; a duplicate is withdrawn by it. */
  onChanged?: (comparison: VersionComparison) => void
}

const CHOICE_HINTS: Record<VersionRelation, string> = {
  DUPLICATE: 'Rút lại bản vừa tải; kho giữ tài liệu đã có.',
  NEW_VERSION: 'Khi được duyệt, bản cũ hết dùng để trả lời; hồ sơ bản cũ vẫn được giữ.',
  OLD_VERSION: 'Được lưu để tra cứu; trợ lý vẫn trả lời theo bản đang dùng.',
  AMENDS: 'Chỉ các Điều được sửa dùng nội dung mới; phần còn lại của tài liệu gốc giữ nguyên.',
  NEW: 'Dùng song song với các tài liệu đã có, không thay tài liệu nào.',
}

const SOURCE_LABELS: Record<string, string> = {
  upload: 'Tải lên',
  pdf: 'PDF nạp sẵn',
  web: 'Web',
  pending: 'Đang chờ duyệt',
}

const ACTION_LABELS: Record<string, string> = { sua_doi: 'Sửa', bo_sung: 'Bổ sung', bai_bo: 'Bãi bỏ' }

const percent = (value: number) => `${Math.floor(value * 100)}%`

/**
 * What an uploaded version turned out to be (ADR 0021): the measured result, the
 * closest documents, the articles that change, and the choice a person makes.
 */
export function ComparisonPanel({ versionId, onChanged }: ComparisonPanelProps) {
  const { message } = AntApp.useApp()
  const queryClient = useQueryClient()
  const queryKey = ['comparison', versionId]
  const query = useQuery({ queryKey, queryFn: () => documentsApi.comparison(versionId) })
  const [picked, setPicked] = useState<{ relation?: VersionRelation; targetId?: string; open?: boolean }>({})

  const saved = (data: VersionComparison) => {
    queryClient.setQueryData(queryKey, data)
    void queryClient.invalidateQueries({ queryKey: ['document-reviews'] })
    onChanged?.(data)
  }
  const choose = useMutation({
    mutationFn: ({ relation, targetId }: { relation: VersionRelation; targetId?: string }) =>
      documentsApi.chooseRelation(versionId, relation, targetId),
    onSuccess: (data) => {
      setPicked({})
      message.success(data.relation === 'DUPLICATE' ? 'Đã rút lại bản trùng.' : 'Đã lưu lựa chọn.')
      saved(data)
    },
    onError: (error) => message.error(error.message),
  })
  const again = useMutation({
    mutationFn: () => documentsApi.compareAgain(versionId),
    onSuccess: (data) => {
      setPicked({})
      saved(data)
    },
    onError: (error) => message.error(error.message),
  })

  if (query.isLoading) return <Skeleton active paragraph={{ rows: 3 }} />
  if (query.isError || !query.data) {
    return (
      <Alert
        type="error"
        showIcon
        title="Không tải được kết quả so sánh."
        action={<Button size="small" onClick={() => query.refetch()}>Thử lại</Button>}
      />
    )
  }

  const data = query.data
  const candidates = data.candidates
  const compareAgain = data.mayChoose ? (
    <Button size="small" icon={<ReloadOutlined />} loading={again.isPending} onClick={() => again.mutate()}>
      So sánh lại
    </Button>
  ) : null

  // UNSURE suggests nothing: the person has to say what the document is.
  const suggested = data.relation ?? (data.verdict && data.verdict !== 'UNSURE' ? data.verdict : undefined)
  const relation = picked.relation ?? suggested
  const targetId = picked.targetId ?? data.relationTargetId ?? data.targetId ?? candidates[0]?.documentId
  const target = candidates.find((item) => item.documentId === targetId)
  const options = (['DUPLICATE', 'NEW_VERSION', 'OLD_VERSION', 'AMENDS', 'NEW'] as VersionRelation[]).filter(
    (item) =>
      item === 'NEW' ||
      (candidates.length > 0 &&
        (item !== 'OLD_VERSION' || data.verdict === 'OLD_VERSION' || data.verdict === 'UNSURE' || data.relation === item)),
  )
  const choosing = data.mayChoose && (data.needsChoice || picked.open)
  const submit = () => {
    if (relation) choose.mutate({ relation, targetId: relation === 'NEW' ? undefined : targetId })
  }
  const saveButton = (onClick?: () => void) => (
    <Button type="primary" disabled={!relation} loading={choose.isPending} onClick={onClick}>
      Xác nhận
    </Button>
  )

  return (
    <div className="comparison">
      {data.comparedAt === null ? (
        <Alert
          type="warning"
          showIcon
          title="Chưa so sánh được với kho tri thức"
          description="Dịch vụ AI có thể đang bận. Bấm “So sánh lại” trước khi duyệt."
          action={compareAgain}
        />
      ) : (
        <>
          <Space wrap size={[8, 4]}>
            <Tag color={VERDICT_COLORS[data.verdict ?? 'NEW']}>{VERDICT_LABELS[data.verdict ?? 'NEW']}</Tag>
            {data.targetTitle ? <strong>{data.targetTitle}</strong> : null}
            <span className="muted text-sm">Đã so với {data.comparedWith} tài liệu</span>
            {compareAgain}
          </Space>
          <ul className="plain-list comparison__reasons">
            {data.reasons.map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
          {data.warnings.map((warning) => (
            <Alert key={warning} type="warning" showIcon title={warning} />
          ))}
        </>
      )}

      {data.relation && !choosing ? (
        <Alert
          type="success"
          showIcon
          title={`Đã chọn: ${RELATION_LABELS[data.relation]}${
            data.relationTargetTitle && data.relation !== 'NEW' ? ` “${data.relationTargetTitle}”` : ''
          }`}
          description={data.relationBy ? `${data.relationBy} · ${formatDateTime(data.relationAt ?? '')}` : undefined}
          action={
            data.mayChoose ? (
              <Button size="small" onClick={() => setPicked({ open: true })}>
                Chọn lại
              </Button>
            ) : null
          }
        />
      ) : null}
      {!data.relation && !choosing && data.mayChoose && candidates.length > 0 ? (
        <Button size="small" onClick={() => setPicked({ open: true, relation: 'NEW_VERSION' })}>
          Không đúng? Chọn lại
        </Button>
      ) : null}

      {choosing ? (
        <div className="comparison__choice">
          <strong>Tài liệu này là gì so với kho?</strong>
          <Radio.Group
            name={`relation-${versionId}`}
            className="choice-group"
            optionType="button"
            buttonStyle="solid"
            value={relation}
            onChange={(event) => setPicked({ ...picked, relation: event.target.value as VersionRelation })}
            options={options.map((item) => ({ value: item, label: RELATION_LABELS[item] }))}
          />
          {relation ? <span className="muted text-sm">{CHOICE_HINTS[relation]}</span> : null}
          {relation && relation !== 'NEW' ? (
            <Radio.Group
              name={`target-${versionId}`}
              className="comparison__targets"
              value={targetId}
              onChange={(event) => setPicked({ ...picked, relation, targetId: event.target.value as string })}
            >
              {candidates.map((item) => (
                <Radio
                  key={item.documentId}
                  value={item.documentId}
                  disabled={relation !== 'DUPLICATE' && (!item.inForce || item.sourceType === 'pending')}
                >
                  {item.title} <span className="muted">· giống {percent(item.overlap)}</span>{' '}
                  <Tag>{SOURCE_LABELS[item.sourceType] ?? item.sourceType}</Tag>
                  {!item.inForce ? (
                    <span className="muted text-sm">đã thay bằng {item.replacedBy ?? 'bản mới hơn'}</span>
                  ) : null}
                </Radio>
              ))}
            </Radio.Group>
          ) : null}
          <Space>
            {relation === 'DUPLICATE' ? (
              <Popconfirm
                title="Rút lại bản vừa tải?"
                description={`Bản này sẽ không được đưa vào kho vì trùng với “${target?.title ?? ''}”.`}
                okText="Rút lại"
                cancelText="Hủy"
                onConfirm={submit}
              >
                {saveButton()}
              </Popconfirm>
            ) : (
              saveButton(submit)
            )}
            {!data.needsChoice ? <Button onClick={() => setPicked({})}>Hủy</Button> : null}
          </Space>
        </div>
      ) : null}

      {data.amendedArticles.length > 0 ? (
        <div>
          <strong>Các Điều bị sửa:</strong>{' '}
          {data.amendedArticles.map((item, index) => (
            <Tag key={index} color={item.action === 'bai_bo' ? 'red' : 'blue'}>
              {ACTION_LABELS[item.action] ?? item.action} Điều {item.article}
              {item.clauses.length ? ` (khoản ${item.clauses.join(', ')})` : ''}
            </Tag>
          ))}
        </div>
      ) : null}
      {data.changes ? <ChangesTable changes={data.changes} /> : null}
    </div>
  )
}

interface ChangeRow {
  key: string
  kind: 'changed' | 'added' | 'removed'
  section: string
  before: string[]
  after: string[]
}

const KIND_TAGS = {
  changed: { label: 'Sửa', color: 'gold' },
  added: { label: 'Thêm', color: 'green' },
  removed: { label: 'Bỏ', color: 'red' },
} as const

const AMENDMENT_REMOVED = 'Bãi bỏ'

const articleNumber = (heading: string) => /^\s*Điều\s+\d+/i.exec(heading)?.[0] ?? heading

function ChangesTable({ changes }: { changes: ComparisonChanges }) {
  const rows: ChangeRow[] = (['changed', 'added', 'removed'] as const).flatMap((kind) =>
    changes[kind].map((item, index) => ({
      key: `${kind}-${index}`,
      kind,
      // Only a renumbered article needs its old name too.
      section:
        item.previousSection && articleNumber(item.previousSection) !== articleNumber(item.section)
          ? `${item.section} (bản cũ: ${item.previousSection})`
          : item.section,
      before: item.before ?? [],
      after: item.after ?? [],
    })),
  )
  const excerpts = (lines: string[]) =>
    lines.length ? lines.map((line, index) => <p key={index}>{line}</p>) : <span className="muted">—</span>
  const columns: TableProps<ChangeRow>['columns'] = [
    {
      title: changes.byArticle ? 'Điều / mục' : 'Phần',
      key: 'section',
      width: '24%',
      render: (_, row) => (
        <>
          <Tag color={KIND_TAGS[row.kind].color}>
            {changes.amendment && row.kind === 'removed' ? AMENDMENT_REMOVED : KIND_TAGS[row.kind].label}
          </Tag> {row.section}
        </>
      ),
    },
    { title: 'Bản trong kho', key: 'before', width: '38%', render: (_, row) => excerpts(row.before) },
    { title: 'Bản vừa tải', key: 'after', width: '38%', render: (_, row) => excerpts(row.after) },
  ]
  return (
    <div className="comparison__changes">
      <div className="row row--wrap">
        <strong>Khác với “{changes.targetTitle}”:</strong>
        <span className="muted text-sm">
          {changes.amendment
            ? `sửa ${changes.changedCount} · thêm ${changes.addedCount} · bãi bỏ ${changes.removedCount} · ${changes.unchangedCount} Điều khác giữ nguyên`
            : `sửa ${changes.changedCount} · thêm ${changes.addedCount} · bỏ ${changes.removedCount} · giữ nguyên ${changes.unchangedCount}`}
        </span>
      </div>
      {changes.amendment ? (
        <p className="muted text-sm">Văn bản chỉ nêu các Điều được sửa; những Điều không nhắc tới vẫn giữ nguyên hiệu lực.</p>
      ) : null}
      {rows.length ? (
        <Table<ChangeRow>
          size="small"
          tableLayout="fixed"
          rowKey="key"
          columns={columns}
          dataSource={rows}
          pagination={rows.length > 8 ? { pageSize: 8, showSizeChanger: false } : false}
          scroll={{ x: 640 }}
        />
      ) : (
        <span className="muted">Không có câu nào khác nhau.</span>
      )}
    </div>
  )
}
