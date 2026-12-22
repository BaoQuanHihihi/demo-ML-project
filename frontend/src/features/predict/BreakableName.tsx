import { Fragment } from 'react'

/** Cho phép ngắt dòng sau dấu `_` (không ngắt giữa từ) cho tên đặc trưng dài. */
export function BreakableName({ text }: { readonly text: string }) {
  const parts = text.split('_')
  return (
    <>
      {parts.map((part, index) => (
        <Fragment key={index}>
          {index > 0 && '_'}
          {index > 0 && <wbr />}
          {part}
        </Fragment>
      ))}
    </>
  )
}
