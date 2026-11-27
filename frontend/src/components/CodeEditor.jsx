// Monaco Editor, bundled locally (no CDN needed) via Vite web workers.
import Editor, { loader } from "@monaco-editor/react";
import * as monaco from "monaco-editor";
import editorWorker from "monaco-editor/esm/vs/editor/editor.worker?worker";
import tsWorker from "monaco-editor/esm/vs/language/typescript/ts.worker?worker";
import { useTheme } from "../context/ThemeContext";
import { Spinner } from "./ui";

self.MonacoEnvironment = {
  getWorker(_, label) {
    if (label === "typescript" || label === "javascript") return new tsWorker();
    return new editorWorker();
  },
};
loader.config({ monaco });

export default function CodeEditor({ value, onChange, language = "python", readOnly = false, height = "100%", editorKey }) {
  const theme = useTheme().theme === "dark" ? "vs-dark" : "vs";
  return (
    <Editor
      key={editorKey}
      height={height}
      language={language}
      theme={theme}
      value={value}
      onChange={(v) => onChange && onChange(v ?? "")}
      loading={<div className="center-pad"><Spinner large /> Loading editor...</div>}
      options={{
        readOnly,
        fontSize: 13.5,
        minimap: { enabled: false },
        scrollBeyondLastLine: false,
        automaticLayout: true,
        tabSize: language === "python" ? 4 : 2,
        renderWhitespace: "selection",
        wordWrap: "on",
      }}
    />
  );
}
