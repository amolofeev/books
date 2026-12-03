import { exec } from "node:child_process"
import { promisify } from "node:util"
import { Plugin } from "@opencode/plugin"
import { IdleHook } from "./contract"

const PLUGIN_ID = "idle-hook"

// Подписываемся на весь жизненный цикл агентского прогона сессии.
// Обрабатываем пока только `succeeded` — остальные перехватываем «на будущее».
const TERMINAL_EVENT_TYPES = [
  // Прогон агента начался (обработка сообщения запущена).
  "session.execution.started",
  // Прогон завершился успешно. Наш основной сценарий.
  "session.execution.succeeded",
  // Прогон упал: ошибка провайдера/модели/сети, лимиты, фатальная ошибка петли
  // (data.error: { type, message, status?, response?, retryAfterMs? }).
  // НЕ срабатывает на ненулевой код наших команд — это остаётся `succeeded`.
  "session.execution.failed",
  // Прогон прерван (data.reason: "user" | "shutdown" | "superseded" | "inactivity").
  "session.execution.interrupted",
  // Сессия ушла в простой (вне выполнения). Эквивалент «терминального» состояния.
  "session.idle",
] as const

type TerminalEventType = (typeof TERMINAL_EVENT_TYPES)[number]

type TerminalEvent = {
  id: string
  created: number
  type: TerminalEventType
  data: {
    sessionID: string
    error?: unknown
    reason?: string
  }
}

const execAsync = promisify(exec)

type GateConfig = { label: string; command: string }

// Читаем гейты из options плагина (ctx.options.gates).
// Нет гейтов в конфиге — плагин ничего не делает.
function readGates(options: Record<string, unknown>): GateConfig[] {
  const raw = options.gates
  if (!Array.isArray(raw)) return []

  return raw.flatMap((entry) => {
    if (typeof entry !== "object" || entry === null) return []
    const { label, command } = entry as { label?: unknown; command?: unknown }
    if (typeof label !== "string" || typeof command !== "string") return []
    return [{ label, command }]
  })
}

type CmdResult = [ret: string, code: number]
type Cmd = (() => Promise<CmdResult>) & { label: string }

export default Plugin.define({
  id: PLUGIN_ID,
  async setup(ctx) {
    const directory = ctx.location.directory

    // Гейты берём из конфига (ctx.options.gates).
    // Пустой список — итерация ниже просто ничего не делает.
    const gates = readGates(ctx.options as Record<string, unknown>)

    // Регистрируем RPC: серверная часть эмитит события, TUI-часть их рисует.
    // Модель этих событий не видит — в контекст сессии они не попадают.
    const rpc = await ctx.rpc.register(IdleHook, {})

    const shell =
      (label: string, command: string): Cmd => {
        const run = async (): Promise<CmdResult> => {
          try {
            const { stdout, stderr } = await execAsync(command, { cwd: directory })
            return [stdout || stderr, 0]
          } catch (error) {
            const e = error as { stdout?: string; stderr?: string; code?: number | string }
            const code = typeof e.code === "number" ? e.code : 1
            return [e.stdout || e.stderr || String(error), code]
          }
        }
        return Object.assign(run, { label })
      }

    const cmds: Cmd[] = gates.map((gate) => shell(gate.label, gate.command))

    const controller = new AbortController()

    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({
          types: [...TERMINAL_EVENT_TYPES],
          signal: controller.signal,
        })) {
          const terminal = event as TerminalEvent

          // Основной сценарий: прогон успешно завершён — прогоняем tox-задачи.
          if (terminal.type === "session.execution.succeeded") {
            const sessionID = terminal.data.sessionID

            await rpc.events.emit("started", { sessionID, total: cmds.length })

            let failed: { label: string; code: number; output: string } | undefined
            for (const cmd of cmds) {
              await rpc.events.emit("gate", { sessionID, label: cmd.label, status: "running" })

              const startedAt = Date.now()
              const [output, code] = await cmd()
              const durationMs = Date.now() - startedAt

              await rpc.events.emit("gate", {
                sessionID,
                label: cmd.label,
                status: code === 0 ? "passed" : "failed",
                code,
                durationMs,
              })

              if (code !== 0) {
                failed = { label: cmd.label, code, output }
                break
              }
            }

            await rpc.events.emit("finished", { sessionID, ok: !failed })

            // На успех в чат ничего не пишем (модель не должна реагировать).
            // На провал — сообщаем, чтобы модель среагировала и починила.
            if (failed) {
              await ctx.session.synthetic({
                sessionID,
                text: `tox -e ${failed.label} failed (exit ${failed.code}):\n${failed.output}`,
                // Без description TUI не показывает synthetic-сообщение в чате.
                description: `tox -e ${failed.label} failed (exit ${failed.code})`,
              })
            }
            continue
          }

          // Перехвачено, но пока не обрабатываем — на будущее.
          //
          // session.execution.started    — прогон только начался.
          // session.execution.failed     — прогон упал (ошибка провайдера/модели/сети,
          //                                лимиты, фатальная ошибка петли). Ошибку см.
          //                                в terminal.data.error.
          // session.execution.interrupted — прогон прерван пользователем/сервером/
          //                                superseded/по неактивности. Причина в
          //                                terminal.data.reason.
          // session.idle                 — сессия ушла в простой вне выполнения.
          continue
        }
      } catch (error) {
        if (controller.signal.aborted) return
        throw error
      }
    })()

    return () => controller.abort()
  },
})
