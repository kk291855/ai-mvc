import client from './client'
import type { Task, TestResult } from '../types'

export const createTask = (url: string) =>
  client.post<{ task_id: string; status: string; ws_url: string; created_at: string }>(
    '/api/tasks',
    { url }
  )

export const getTask = (taskId: string) =>
  client.get<Task>(`/api/tasks/${taskId}`)

export const executeTests = (taskId: string, testIds?: string[]) =>
  client.post(`/api/tasks/${taskId}/execute`, { test_ids: testIds })

export const getResults = (taskId: string) =>
  client.get<TestResult[]>(`/api/tasks/${taskId}/results`)
