import type { AnchorHTMLAttributes, ClassAttributes, HTMLAttributes } from 'react'
import type { ExtraProps } from 'react-markdown'

type MarkdownComponentProps<T extends HTMLElement> = ClassAttributes<T> & HTMLAttributes<T> & ExtraProps

export const markdownComponents = {
  a({ children, ...props }: AnchorHTMLAttributes<HTMLAnchorElement> & ExtraProps) {
    return (
      <a {...props} target="_blank" rel="noreferrer">
        {children}
      </a>
    )
  },
  table({ children, ...props }: MarkdownComponentProps<HTMLTableElement>) {
    return (
      <div className="chat-markdown-table">
        <table {...props}>{children}</table>
      </div>
    )
  },
  code({ children, className, ...props }: MarkdownComponentProps<HTMLElement>) {
    const inline = !className
    if (inline) {
      return (
        <code className="chat-inline-code" {...props}>
          {children}
        </code>
      )
    }

    return (
      <code className={className} {...props}>
        {children}
      </code>
    )
  },
}
