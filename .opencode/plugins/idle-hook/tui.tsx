import { For, Show, createMemo } from "solid-js"
import { Plugin } from "@opencode/plugin/tui"
import { IdleHook } from "./contract"

type GateStatus = "running" | "passed" | "failed"

type Gate = {
  label: string
  status: GateStatus
  code?: number
  durationMs?: number
}

type Run = {
  sessionID: string
  total: number
  gates: Gate[]
  active: boolean
}

// Блок гейтов рисуется секцией в штатном sidebar OpenCode (slot sidebar.content),
// поэтому НЕ перекрывает его содержимое (todo/context/limit/mcp и т.п.).
// События приходят из серверной части через RPC — модель их не видит.
export default Plugin.define({
  id: "idle-hook-tui",
  setup(context) {
    const [state, updateState] = context.storage.memory("idle-hook", {
      initial: { run: undefined as Run | undefined },
    })

    const gates = createMemo(() => state.run?.gates ?? [])

    const setRun = (mutate: (run: Run) => void) =>
      updateState((draft) => {
        if (draft.run) mutate(draft.run)
      })

    // Секция гейтов внутри штатной панели.
    context.ui.slot({
      append: "sidebar.content",
      render: (props) => (
        <Show when={state.run && props.sessionID === state.run.sessionID}>
          <box>
            <text fg={context.theme.text.base}>gates</text>
            <For each={gates()}>
              {(gate) => (
                <text>
                  {icon(gate)} {gate.label} {detail(gate)}
                </text>
              )}
            </For>
          </box>
        </Show>
      ),
    })

    const idle = context.client.rpc(IdleHook)

    // Старт прогона — создаём набор гейтов заново.
    const offStarted = idle.events.on("started", (event) => {
      updateState((draft) => {
        draft.run = {
          sessionID: event.data.sessionID,
          total: event.data.total,
          gates: [],
          active: true,
        }
      })
    })

    const offGate = idle.events.on("gate", (event) => {
      setRun((run) => {
        const next: Gate = {
          label: event.data.label,
          status: event.data.status,
          code: event.data.code,
          durationMs: event.data.durationMs,
        }
        const existing = run.gates.find((gate) => gate.label === next.label)
        if (existing) Object.assign(existing, next)
        else run.gates.push(next)
      })
    })

    const offFinished = idle.events.on("finished", () => {
      setRun((run) => {
        run.active = false
      })
    })

    // Реальный пользовательский ввод очищает блок.
    const offInbox = context.data.on("session.inbox.enqueued", (event) => {
      if (event.data.item.type !== "user") return
      if (state.run?.sessionID !== event.data.sessionID) return
      updateState((draft) => {
        draft.run = undefined
      })
    })

    return () => {
      offStarted()
      offGate()
      offFinished()
      offInbox()
    }
  },
})

function icon(gate: Gate): string {
  if (gate.status === "passed") return "✓"
  if (gate.status === "failed") return "✗"
  return "…"
}

function detail(gate: Gate): string {
  if (gate.status === "running") return ""
  if (gate.status === "failed") return `exit ${gate.code ?? "?"}`
  if (gate.durationMs === undefined) return ""
  return `${(gate.durationMs / 1000).toFixed(2)}s`
}
