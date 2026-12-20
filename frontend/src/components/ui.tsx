import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { AlertCircle, LoaderCircle } from 'lucide-react'

export function Button({ children, className = '', ...props }: ButtonHTMLAttributes<HTMLButtonElement>) { return <button className={`button ${className}`} {...props}>{children}</button> }
export function Card({ children, className = '' }: { children: ReactNode; className?: string }) { return <section className={`card ${className}`}>{children}</section> }
export function Loading() { return <div className="loading"><LoaderCircle size={20} /> Loading your learning space…</div> }
export function ErrorMessage({ message }: { message: string }) { return <div className="error"><AlertCircle size={18} /> {message}</div> }
export function Empty({ title, children }: { title: string; children: ReactNode }) { return <div className="empty"><strong>{title}</strong><span>{children}</span></div> }
export function Metric({ label, value, icon }: { label: string; value: string | number; icon?: ReactNode }) { return <Card className="metric"><div className="metric-icon">{icon}</div><div><span>{label}</span><strong>{value}</strong></div></Card> }
