import { useEffect, useRef, useState } from 'react'
import type { WSMessage } from '../types'

type ConnectionState = 'connecting' | 'open' | 'closed' | 'error'

export function useWebSocket(taskId: string | null) {
  const [messages, setMessages] = useState<WSMessage[]>([])
  const [lastMessage, setLastMessage] = useState<WSMessage | null>(null)
  const [connectionState, setConnectionState] = useState<ConnectionState>('closed')
  const wsRef = useRef<WebSocket | null>(null)
  const retryRef = useRef(0)
  const taskIdRef = useRef(taskId)
  taskIdRef.current = taskId

  useEffect(() => {
    if (!taskId) return

    retryRef.current = 0
    setMessages([])
    setLastMessage(null)

    let destroyed = false

    const connect = () => {
      if (destroyed) return
      setConnectionState('connecting')
      const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const wsHost = window.location.hostname
      const ws = new WebSocket(`${wsProtocol}//${wsHost}:8000/ws/${taskId}`)
      wsRef.current = ws

      ws.onopen = () => {
        setConnectionState('open')
        retryRef.current = 0
      }

      ws.onmessage = (e) => {
        try {
          const msg: WSMessage = JSON.parse(e.data)
          if (msg.type === 'ping') {
            ws.send('ping')
            return
          }
          setMessages((prev) => [...prev, msg])
          setLastMessage(msg)
        } catch {
          // ignore parse errors
        }
      }

      ws.onerror = () => {
        setConnectionState('error')
      }

      ws.onclose = () => {
        setConnectionState('closed')
        // 只有在组件仍然挂载时才重连，避免旧组件的关闭事件创建僵尸连接
        if (!destroyed && retryRef.current < 3 && taskIdRef.current === taskId) {
          retryRef.current++
          setTimeout(connect, 1000 * retryRef.current)
        }
      }
    }

    connect()

    return () => {
      destroyed = true
      wsRef.current?.close()
    }
  }, [taskId])

  return { messages, lastMessage, connectionState }
}
