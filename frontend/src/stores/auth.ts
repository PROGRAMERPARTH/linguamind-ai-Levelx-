import { create } from 'zustand'
import type { User } from '../types'
import { api } from '../services/api'

type AuthState = { user: User | null; loading: boolean; setTokens: (access: string, refresh: string) => Promise<void>; load: () => Promise<void>; logout: () => void }
export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  loading: true,
  setTokens: async (access, refresh) => { localStorage.setItem('linguamind_access_token', access); localStorage.setItem('linguamind_refresh_token', refresh); const user = await api<User>('/users/me'); set({ user, loading: false }) },
  load: async () => { if (!localStorage.getItem('linguamind_access_token')) return set({ loading: false }); try { set({ user: await api<User>('/users/me'), loading: false }) } catch { localStorage.removeItem('linguamind_access_token'); localStorage.removeItem('linguamind_refresh_token'); set({ user: null, loading: false }) } },
  logout: () => { localStorage.removeItem('linguamind_access_token'); localStorage.removeItem('linguamind_refresh_token'); set({ user: null, loading: false }) },
}))
