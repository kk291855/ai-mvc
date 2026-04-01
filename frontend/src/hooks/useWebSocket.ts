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

    const connect = () => {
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
        if (retryRef.current < 3 && taskIdRef.current === taskId) {
          retryRef.current++
          setTimeout(connect, 1000 * retryRef.current)
        }
      }
    }

    connect()

    return () => {
      wsRef.current?.close()
    }
  }, [taskId])

  return { messages, lastMessage, connectionState }
}
