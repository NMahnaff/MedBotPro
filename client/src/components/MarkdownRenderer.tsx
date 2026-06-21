/**
 * MarkdownRenderer - Renders AI medical responses with proper formatting.
 * Converts **bold**, *italic*, bullet lists, headers, etc. without any library.
 */

interface Props {
    content: string;
    className?: string;
}

const MarkdownRenderer = ({ content, className = '' }: Props) => {
    // Convert markdown to React-safe HTML-like structure
    const renderLine = (line: string, idx: number) => {
        // Empty line
        if (!line.trim()) return <div key={idx} className="h-1.5" />;

        // H1 - ## Title
        if (line.startsWith('## ')) {
            return (
                <h2 key={idx} className="text-base font-bold text-slate-800 mt-3 mb-1 first:mt-0">
                    {renderInline(line.slice(3))}
                </h2>
            );
        }

        // H2 - ### Title
        if (line.startsWith('### ')) {
            return (
                <h3 key={idx} className="text-sm font-bold text-slate-700 mt-2 mb-0.5">
                    {renderInline(line.slice(4))}
                </h3>
            );
        }

        // Bullet point • or - or *
        if (/^[•\-\*]\s/.test(line)) {
            return (
                <div key={idx} className="flex items-start gap-2 ml-1 my-0.5">
                    <span className="text-blue-500 mt-0.5 shrink-0 font-bold text-xs">•</span>
                    <span className="text-sm leading-relaxed">{renderInline(line.slice(2))}</span>
                </div>
            );
        }

        // Numbered list 1. 2. etc.
        const numMatch = line.match(/^(\d+)\.\s(.+)/);
        if (numMatch) {
            return (
                <div key={idx} className="flex items-start gap-2 ml-1 my-0.5">
                    <span className="text-blue-500 shrink-0 font-bold text-xs min-w-[16px]">{numMatch[1]}.</span>
                    <span className="text-sm leading-relaxed">{renderInline(numMatch[2])}</span>
                </div>
            );
        }

        // Regular paragraph
        return (
            <p key={idx} className="text-sm leading-relaxed my-0.5">
                {renderInline(line)}
            </p>
        );
    };

    // Render inline formatting: **bold**, *italic*, `code`
    const renderInline = (text: string): React.ReactNode => {
        const parts: React.ReactNode[] = [];
        let remaining = text;
        let keyIdx = 0;

        while (remaining.length > 0) {
            // **bold**
            const boldMatch = remaining.match(/^(.*?)\*\*(.+?)\*\*(.*)/s);
            if (boldMatch) {
                if (boldMatch[1]) parts.push(<span key={keyIdx++}>{boldMatch[1]}</span>);
                parts.push(<strong key={keyIdx++} className="font-semibold text-slate-800">{boldMatch[2]}</strong>);
                remaining = boldMatch[3];
                continue;
            }

            // *italic*
            const italicMatch = remaining.match(/^(.*?)\*(.+?)\*(.*)/s);
            if (italicMatch) {
                if (italicMatch[1]) parts.push(<span key={keyIdx++}>{italicMatch[1]}</span>);
                parts.push(<em key={keyIdx++} className="italic text-slate-600">{italicMatch[2]}</em>);
                remaining = italicMatch[3];
                continue;
            }

            // `code`
            const codeMatch = remaining.match(/^(.*?)`(.+?)`(.*)/s);
            if (codeMatch) {
                if (codeMatch[1]) parts.push(<span key={keyIdx++}>{codeMatch[1]}</span>);
                parts.push(
                    <code key={keyIdx++} className="bg-slate-100 text-blue-700 px-1.5 py-0.5 rounded text-xs font-mono">
                        {codeMatch[2]}
                    </code>
                );
                remaining = codeMatch[3];
                continue;
            }

            // No more patterns — output rest of string
            parts.push(<span key={keyIdx++}>{remaining}</span>);
            break;
        }

        return parts.length === 1 ? parts[0] : <>{parts}</>;
    };

    const lines = content.split('\n');

    return (
        <div className={`space-y-0.5 ${className}`}>
            {lines.map((line, idx) => renderLine(line, idx))}
        </div>
    );
};

export default MarkdownRenderer;
