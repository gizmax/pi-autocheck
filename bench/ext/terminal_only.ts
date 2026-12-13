// Terminal-only baseline in the HarnessMM setting: the single `terminal` tool with the same receipt format, no plans.
import { Type } from "typebox";
import { modelReceiptText, runTerminal } from "../hmm/src/terminal.ts";
export default function (pi: any) {
  pi.registerTool({
    name: "terminal", label: "Terminal",
    description: "Run one shell command and return its native receipt {return_code, stdout, stderr}.",
    promptSnippet: "Run a shell command",
    parameters: Type.Object({ command: Type.String({ description: "Shell command to run" }),
      cwd: Type.Optional(Type.String()), timeout_sec: Type.Optional(Type.Integer()) }),
    async execute(_id: string, params: any, signal: any, _u: any, ctx: any) {
      const r = await runTerminal(params, { cwd: ctx.cwd, signal });
      return { content: [{ type: "text", text: modelReceiptText(r) }], details: { returnCode: r.return_code } };
    },
  });
}
