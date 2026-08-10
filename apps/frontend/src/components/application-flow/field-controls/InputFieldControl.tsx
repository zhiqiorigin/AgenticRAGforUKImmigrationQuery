import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import type { ApplicationFlowFieldConfig } from '../../../features/application/workflow-schema'
import type { ApplicationFieldControlProps } from './types'

const WEEKDAY_LABELS = ['一', '二', '三', '四', '五', '六', '日']
const CALENDAR_WIDTH = 320
const CALENDAR_ESTIMATED_HEIGHT = 350
const CALENDAR_VIEWPORT_GAP = 12

type CalendarPosition = {
  left: number
  placement: 'above' | 'below'
  top: number
  width: number
}

function parseDateValue(value: string) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value)
  if (!match) return null
  const year = Number(match[1])
  const month = Number(match[2]) - 1
  const day = Number(match[3])
  const date = new Date(year, month, day)
  return date.getFullYear() === year
    && date.getMonth() === month
    && date.getDate() === day
    ? date
    : null
}

function dateValue(date: Date) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function displayDate(value: string) {
  const date = parseDateValue(value)
  return date
    ? `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日`
    : ''
}

function DateInputControl({
  config,
  inputId,
  value,
  required,
  onChange,
}: ApplicationFieldControlProps) {
  const selectedDate = parseDateValue(value)
  const [open, setOpen] = useState(false)
  const [viewDate, setViewDate] = useState(
    () => selectedDate ?? new Date(),
  )
  const wrapperRef = useRef<HTMLDivElement>(null)
  const calendarRef = useRef<HTMLDivElement>(null)
  const [calendarPosition, setCalendarPosition] = useState<CalendarPosition | null>(null)
  const calendarId = `${inputId}-calendar`

  const updateCalendarPosition = () => {
    const trigger = wrapperRef.current?.getBoundingClientRect()
    if (!trigger) return

    const width = Math.min(CALENDAR_WIDTH, window.innerWidth - CALENDAR_VIEWPORT_GAP * 2)
    const left = Math.min(
      Math.max(CALENDAR_VIEWPORT_GAP, trigger.right - width),
      window.innerWidth - width - CALENDAR_VIEWPORT_GAP,
    )
    const placement = trigger.top >= CALENDAR_ESTIMATED_HEIGHT + CALENDAR_VIEWPORT_GAP
      ? 'above'
      : 'below'

    setCalendarPosition({
      left,
      placement,
      top: placement === 'above'
        ? trigger.top - 8
        : trigger.bottom + 8,
      width,
    })
  }

  useEffect(() => {
    if (!open) return
    const handlePointerDown = (event: PointerEvent) => {
      const target = event.target as Node
      if (
        !wrapperRef.current?.contains(target)
        && !calendarRef.current?.contains(target)
      ) {
        setOpen(false)
      }
    }
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('pointerdown', handlePointerDown)
    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('pointerdown', handlePointerDown)
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [open])

  useLayoutEffect(() => {
    if (!open) return
    /* eslint-disable react-hooks/set-state-in-effect */
    updateCalendarPosition()
    const handlePositionChange = () => updateCalendarPosition()
    /* eslint-enable react-hooks/set-state-in-effect */
    window.addEventListener('resize', handlePositionChange)
    document.addEventListener('scroll', handlePositionChange, true)
    return () => {
      window.removeEventListener('resize', handlePositionChange)
      document.removeEventListener('scroll', handlePositionChange, true)
    }
  }, [open])

  const calendarDays = useMemo(() => {
    const year = viewDate.getFullYear()
    const month = viewDate.getMonth()
    const firstWeekday = (new Date(year, month, 1).getDay() + 6) % 7
    const daysInMonth = new Date(year, month + 1, 0).getDate()
    return [
      ...Array<null>(firstWeekday).fill(null),
      ...Array.from({ length: daysInMonth }, (_, index) => index + 1),
    ]
  }, [viewDate])

  const changeMonth = (offset: number) => {
    setViewDate((current) =>
      new Date(current.getFullYear(), current.getMonth() + offset, 1),
    )
  }

  const chooseDate = (day: number) => {
    onChange(dateValue(new Date(viewDate.getFullYear(), viewDate.getMonth(), day)))
    setOpen(false)
  }

  const openCalendar = () => {
    setViewDate(selectedDate ?? new Date())
    updateCalendarPosition()
    setOpen(true)
  }

  const calendar = open && calendarPosition ? (
    <div
      className="date-picker-popover"
      data-placement={calendarPosition.placement}
      id={calendarId}
      ref={calendarRef}
      role="dialog"
      aria-label="选择申请日期"
      style={{
        left: calendarPosition.left,
        top: calendarPosition.top,
        width: calendarPosition.width,
      }}
    >
      <div className="date-picker-header">
        <button type="button" aria-label="上一个月" onClick={() => changeMonth(-1)}>
          ‹
        </button>
        <strong>{viewDate.getFullYear()}年{viewDate.getMonth() + 1}月</strong>
        <button type="button" aria-label="下一个月" onClick={() => changeMonth(1)}>
          ›
        </button>
      </div>
      <div className="date-picker-weekdays" aria-hidden="true">
        {WEEKDAY_LABELS.map((label) => <span key={label}>{label}</span>)}
      </div>
      <div className="date-picker-days">
        {calendarDays.map((day, index) => day ? (
          <button
            type="button"
            data-selected={
              selectedDate?.getFullYear() === viewDate.getFullYear()
              && selectedDate.getMonth() === viewDate.getMonth()
              && selectedDate.getDate() === day
            }
            data-today={
              dateValue(new Date())
              === dateValue(new Date(viewDate.getFullYear(), viewDate.getMonth(), day))
            }
            aria-label={`${viewDate.getFullYear()}年${viewDate.getMonth() + 1}月${day}日`}
            onClick={() => chooseDate(day)}
            key={day}
          >
            {day}
          </button>
        ) : <span key={`empty-${index}`} />)}
      </div>
      <div className="date-picker-actions">
        <button
          type="button"
          onClick={() => {
            onChange('')
            setOpen(false)
          }}
          disabled={!value}
        >
          清除日期
        </button>
        <button
          type="button"
          onClick={() => {
            onChange(dateValue(new Date()))
            setOpen(false)
          }}
        >
          今天
        </button>
      </div>
    </div>
  ) : null

  return (
    <div className="date-field-control" ref={wrapperRef}>
      <input
        id={inputId}
        type="text"
        value={displayDate(value)}
        placeholder={config.placeholder || '请选择申请日期'}
        readOnly
        required={required}
        title={config.validation?.message}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={calendarId}
        onClick={openCalendar}
        onKeyDown={(event) => {
          if (event.key === 'Enter' || event.key === ' ' || event.key === 'ArrowDown') {
            event.preventDefault()
            openCalendar()
          }
        }}
      />
      <span className="date-field-icon" aria-hidden="true">
        <svg viewBox="0 0 24 24" focusable="false">
          <path d="M7 3v3M17 3v3M4.5 9h15M6.5 5h11a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2h-11a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2Z" />
          <path d="M8 12h2M14 12h2M8 16h2M14 16h2" />
        </svg>
      </span>
      {calendar ? createPortal(calendar, document.body) : null}
    </div>
  )
}

function inputType(dataType: ApplicationFlowFieldConfig['dataType']) {
  if (dataType === 'number' || dataType === 'money') return 'number'
  if (dataType === 'email') return 'email'
  if (dataType === 'tel') return 'tel'
  return 'text'
}

export function InputFieldControl({
  config,
  inputId,
  value,
  required,
  onChange,
}: ApplicationFieldControlProps) {
  if (config.dataType === 'date') {
    return (
      <DateInputControl
        config={config}
        inputId={inputId}
        value={value}
        required={required}
        onChange={onChange}
      />
    )
  }

  return (
    <input
      id={inputId}
      type={inputType(config.dataType)}
      inputMode={config.dataType === 'money' ? 'decimal' : undefined}
      value={value}
      placeholder={config.placeholder}
      required={required}
      minLength={config.validation?.minLength}
      maxLength={config.validation?.maxLength}
      min={config.validation?.min}
      max={config.validation?.max}
      pattern={config.validation?.pattern}
      title={config.validation?.message}
      step={config.dataType === 'money' ? '0.01' : undefined}
      onChange={(event) => onChange(event.target.value)}
    />
  )
}
