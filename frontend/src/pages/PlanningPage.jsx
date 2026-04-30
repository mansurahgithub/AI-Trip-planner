import React, { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { CheckCircle, Clock, AlertCircle, Loader, Zap, Globe, ChevronRight } from 'lucide-react'
import { getStatus } from '../utils/api'

const AGENT_INFO = {
  orchestrator:   { label: 'Orchestrator Agent',     emoji: '', desc: 'Coordinating all agents and resolving conflicts' },
  user_input:     { label: 'User Input Agent',       emoji: '', desc: 'Validating and enriching your requirements' },
  weather:        { label: 'Weather Agent',           emoji: '', desc: 'Fetching weather forecast for your destination' },
  transport:      { label: 'Transport Agent',         emoji: '', desc: 'Searching flights and transport options' },
  hotel:          { label: 'Hotel Agent',             emoji: '', desc: 'Finding best accommodations within budget' },
  places:         { label: 'Places Explorer Agent',  emoji: '', desc: 'Discovering tourist attractions and experiences' },
  budget:         { label: 'Budget Agent',            emoji: '', desc: 'Optimizing cost allocation and budget breakdown' },
  itinerary:      { label: 'Itinerary Agent',         emoji: '', desc: 'Crafting your personalized day-by-day plan' },
  review:         { label: 'Final Review Agent',      emoji: '', desc: 'Validating completeness and resolving conflicts' },
  pdf_generator:  { label: 'PDF Generator Agent',    emoji: '', desc: 'Creating your professional travel report' },
}

const STATUS_CONFIG = {
  pending:   { color: 'text-night-500',  bg: 'bg-night-800',  icon: Clock,       label: 'Waiting' },
  running:   { color: 'text-brand-400',  bg: 'bg-brand-950',  icon: Loader,      label: 'Running' },
  completed: { color: 'text-emerald-400',bg: 'bg-emerald-950',icon: CheckCircle, label: 'Done' },
  failed:    { color: 'text-red-400',    bg: 'bg-red-950',    icon: AlertCircle, label: 'Failed' },
}

export default function PlanningPage() {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const [status, setStatus] = useState(null)
  const [messages, setMessages] = useState([])
  const [dots, setDots] = useState('.')
  const pollRef = useRef(null)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    const poll = async () => {
      try {
        const data = await getStatus(sessionId)
        setStatus(data)
        setMessages(data.messages || [])
        
        if (data.status === 'completed') {
          clearInterval(pollRef.current)
          setTimeout(() => navigate(`/results/${sessionId}`), 1500)
        }
        if (data.status === 'failed') {
          clearInterval(pollRef.current)
        }
      } catch (err) {
        console.error('Status poll error:', err)
      }
    }
    
    poll()
    pollRef.current = setInterval(poll, 1500)
    return () => clearInterval(pollRef.current)
  }, [sessionId])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  useEffect(() => {
    const d = setInterval(() => setDots(p => p.length >= 3 ? '.' : p + '.'), 500)
    return () => clearInterval(d)
  }, [])

  const agentStatuses = status?.agent_statuses || {}
  const progress = status?.progress_percent || 0

  return (
    <div className="min-h-screen bg-night-950 relative overflow-hidden">
      {/* Background orbs */}
      <div className="absolute top-0 right-0 w-96 h-96 bg-brand-700 orb" />
      <div className="absolute bottom-0 left-0 w-80 h-80 bg-purple-700 orb" />

      <div className="relative z-10 max-w-5xl mx-auto px-6 py-12">
        
        {/* Header */}
        <div className="text-center mb-12">
          <motion.div
            animate={{ rotate: 360 }}
            transition={{ duration: 8, repeat: Infinity, ease: 'linear' }}
            className="w-16 h-16 mx-auto mb-4 bg-gradient-to-br from-brand-500 to-purple-600 rounded-2xl flex items-center justify-center shadow-xl shadow-brand-900/50"
          >
            <Zap className="w-8 h-8 text-white" />
          </motion.div>
          <h1 className="font-display text-4xl font-bold text-white mb-2">
            AI Agents at Work
          </h1>
          <p className="text-night-400 font-body">
            Your personalized trip is being crafted by our multi-agent system{dots}
          </p>
        </div>

        {/* Progress Bar */}
        <div className="mb-10">
          <div className="flex justify-between items-center mb-2">
            <span className="text-night-400 text-sm font-body">Overall Progress</span>
            <span className="text-brand-300 text-sm font-mono font-semibold">{progress}%</span>
          </div>
          <div className="h-2 bg-night-800 rounded-full overflow-hidden">
            <motion.div
              className="h-full bg-gradient-to-r from-brand-500 to-purple-500 rounded-full"
              style={{ width: `${progress}%` }}
              transition={{ duration: 0.8, ease: 'easeOut' }}
            />
          </div>
          {status?.status === 'completed' && (
            <motion.div
              initial={{ opacity: 0, y: 5 }}
              animate={{ opacity: 1, y: 0 }}
              className="text-center text-emerald-400 font-body text-sm mt-2"
            >
               All agents completed! Redirecting to your trip plan...
            </motion.div>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          
          {/* Agent Grid */}
          <div>
            <h2 className="text-night-300 font-body font-semibold text-sm uppercase tracking-wider mb-4">
              Agent Status
            </h2>
            <div className="space-y-2">
              {Object.entries(AGENT_INFO).map(([key, info]) => {
                const status_str = agentStatuses[key] || 'pending'
                const config = STATUS_CONFIG[status_str] || STATUS_CONFIG.pending
                const Icon = config.icon
                const isRunning = status_str === 'running'
                
                return (
                  <motion.div
                    key={key}
                    layout
                    className={`flex items-center gap-3 p-3 rounded-xl border transition-all
                      ${isRunning 
                        ? 'border-brand-500/40 bg-brand-950/40' 
                        : status_str === 'completed'
                          ? 'border-emerald-800/30 bg-emerald-950/20'
                          : 'border-night-700/50 bg-night-800/30'
                      }`}
                  >
                    <div className="text-2xl flex-shrink-0">{info.emoji}</div>
                    <div className="flex-1 min-w-0">
                      <div className="text-white font-body font-medium text-sm">{info.label}</div>
                      {isRunning && (
                        <div className="text-night-400 text-xs font-body truncate">{info.desc}</div>
                      )}
                    </div>
                    <div className={`flex items-center gap-1 text-xs font-body ${config.color}`}>
                      <Icon className={`w-3.5 h-3.5 ${isRunning ? 'animate-spin' : ''}`} />
                      <span className="hidden sm:inline">{config.label}</span>
                    </div>
                  </motion.div>
                )
              })}
            </div>
          </div>

          {/* Log Panel */}
          <div>
            <h2 className="text-night-300 font-body font-semibold text-sm uppercase tracking-wider mb-4">
              Live Activity Log
            </h2>
            <div className="h-[480px] bg-night-900 border border-night-700 rounded-xl p-4 overflow-y-auto font-mono">
              {messages.length === 0 && (
                <div className="text-night-600 text-xs">Initializing agents...</div>
              )}
              <AnimatePresence>
                {messages.map((msg, i) => (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, x: -10 }}
                    animate={{ opacity: 1, x: 0 }}
                    className="text-xs mb-2 leading-relaxed"
                  >
                    <span className="text-night-600 mr-2 select-none">{String(i + 1).padStart(2, '0')}</span>
                    <span className={
                      msg.includes('') ? 'text-emerald-400' :
                      msg.includes('') ? 'text-amber-400' :
                      msg.includes('') ? 'text-red-400' :
                      msg.includes('') ? 'text-brand-400' :
                      'text-night-300'
                    }>{msg}</span>
                  </motion.div>
                ))}
              </AnimatePresence>
              {status?.status === 'running' && (
                <div className="text-brand-400 text-xs mt-1 status-running"></div>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Stats */}
            <div className="grid grid-cols-3 gap-2 mt-3">
              {[
                { label: 'Completed', value: Object.values(agentStatuses).filter(s => s === 'completed').length, color: 'text-emerald-400' },
                { label: 'Running', value: Object.values(agentStatuses).filter(s => s === 'running').length, color: 'text-brand-400' },
                { label: 'Pending', value: Object.values(agentStatuses).filter(s => s === 'pending').length, color: 'text-night-400' },
              ].map(stat => (
                <div key={stat.label} className="bg-night-800 rounded-lg p-2.5 text-center">
                  <div className={`font-mono font-bold text-xl ${stat.color}`}>{stat.value}</div>
                  <div className="text-night-500 text-xs font-body">{stat.label}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

