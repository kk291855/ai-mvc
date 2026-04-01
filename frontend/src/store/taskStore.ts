import { create } from 'zustand'
import type { Task } from '../types'

interface TaskStore {
  currentTaskId: string | null
  task: Task | null
  setTaskId: (id: string) => void
  setTask: (task: Task) => void
  reset: () => void
}

export const useTaskStore = create<TaskStore>((set) => ({
  currentTaskId: null,
  task: null,
  setTaskId: (id) => set({ currentTaskId: id }),
  setTask: (task) => set({ task }),
  reset: () => set({ currentTaskId: null, task: null }),
}))
