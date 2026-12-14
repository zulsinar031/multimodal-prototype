import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

// Tailwind classes for each element, since the default reset strips list and heading styles.
const components = {
  p: (props) => <p className="mb-3 last:mb-0" {...props} />,
  strong: (props) => <strong className="font-semibold text-zinc-100" {...props} />,
  em: (props) => <em className="italic" {...props} />,
  ul: (props) => <ul className="list-disc pl-6 mb-3 space-y-1" {...props} />,
  ol: (props) => <ol className="list-decimal pl-6 mb-3 space-y-1" {...props} />,
  li: (props) => <li className="pl-1" {...props} />,
  h1: (props) => <h1 className="text-lg font-semibold text-zinc-100 mt-4 mb-2" {...props} />,
  h2: (props) => <h2 className="text-base font-semibold text-zinc-100 mt-4 mb-2" {...props} />,
  h3: (props) => <h3 className="text-[15px] font-semibold text-zinc-100 mt-3 mb-1.5" {...props} />,
  a: (props) => (
    <a className="text-zinc-100 underline underline-offset-2 hover:text-white" target="_blank" rel="noreferrer" {...props} />
  ),
  blockquote: (props) => <blockquote className="border-l-2 border-zinc-600 pl-4 text-zinc-400 mb-3" {...props} />,
  hr: () => <hr className="border-line my-4" />,
  code: ({ className, children, ...props }) =>
    className ? (
      <code className={`${className} text-[13px]`} {...props}>{children}</code>
    ) : (
      <code className="bg-zinc-800 border border-line rounded px-1.5 py-0.5 text-[13px]" {...props}>{children}</code>
    ),
  pre: (props) => <pre className="bg-panel border border-line rounded-xl p-4 overflow-x-auto mb-3" {...props} />,
  table: (props) => (
    <div className="overflow-x-auto mb-3">
      <table className="text-sm border-collapse" {...props} />
    </div>
  ),
  th: (props) => <th className="border border-line px-3 py-1.5 text-left font-semibold" {...props} />,
  td: (props) => <td className="border border-line px-3 py-1.5" {...props} />,
}

export default function Markdown({ children }) {
  return (
    <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
      {children}
    </ReactMarkdown>
  )
}
