import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { Plane, MapPin, Calendar, Users, DollarSign, Hotel, Utensils, 
         Heart, Star, ChevronRight, ChevronLeft, Sparkles, Globe } from 'lucide-react'
import toast from 'react-hot-toast'
import { planTrip } from '../utils/api'

const STEPS = [
  { id: 1, title: 'Where to?', icon: MapPin, desc: 'Your journey begins here' },
  { id: 2, title: 'When & Who', icon: Calendar, desc: 'Dates and travelers' },
  { id: 3, title: 'Budget & Style', icon: DollarSign, desc: 'Set your spending plan' },
  { id: 4, title: 'Preferences', icon: Heart, desc: 'Personalize your trip' },
]

const TRAVEL_TYPES = ['solo', 'couple', 'family', 'business', 'friends']
const HOTEL_PREFS = ['budget', 'mid-range', 'luxury']
const FOOD_PREFS = ['local cuisine', 'vegetarian', 'non-vegetarian', 'vegan', 'seafood', 'continental']
const TRANSPORT_PREFS = ['flight', 'train', 'car', 'bus']
const INTERESTS = ['beach', 'mountains', 'culture', 'history', 'nightlife', 'adventure', 
                   'food tours', 'shopping', 'wildlife', 'photography', 'wellness', 'spiritual']

const defaultForm = {
  source: '',
  destination: '',
  start_date: '',
  end_date: '',
  budget: 30000,
  currency: 'INR',
  num_travelers: 2,
  travel_type: 'couple',
  hotel_preference: 'mid-range',
  food_preference: 'local cuisine',
  transport_preference: 'flight',
  places_of_interest: [],
  special_requests: '',
  traveler_name: '',
  email: '',
}

export default function HomePage() {
  const [step, setStep] = useState(1)
  const [form, setForm] = useState(defaultForm)
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const set = (key, val) => setForm(prev => ({ ...prev, [key]: val }))

  const toggleInterest = (interest) => {
    set('places_of_interest', 
      form.places_of_interest.includes(interest)
        ? form.places_of_interest.filter(i => i !== interest)
        : [...form.places_of_interest, interest]
    )
  }

  const handleSubmit = async () => {
    if (!form.source || !form.destination) {
      toast.error('Please enter source and destination')
      return
    }
    if (!form.start_date || !form.end_date) {
      toast.error('Please select travel dates')
      return
    }
    setLoading(true)
    try {
      const result = await planTrip(form)
      toast.success('Trip planning started! ')
      navigate(`/planning/${result.session_id}`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to start planning. Is the backend running?')
      setLoading(false)
    }
  }

  const canNext = () => {
    if (step === 1) return form.source && form.destination
    if (step === 2) return form.start_date && form.end_date
    return true
  }

  return (
    <div className="min-h-screen bg-night-950 relative overflow-hidden">
      {/* Background orbs */}
      <div className="absolute top-20 left-10 w-96 h-96 bg-brand-600 orb" />
      <div className="absolute bottom-20 right-10 w-80 h-80 bg-purple-600 orb" />
      <div className="absolute top-1/2 left-1/2 w-64 h-64 bg-teal-500 orb" style={{transform:'translate(-50%,-50%)'}} />

      {/* Header */}
      <header className="relative z-10 px-8 pt-8">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-brand-500 to-purple-500 rounded-xl flex items-center justify-center">
              <Globe className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="font-display font-bold text-white text-xl">AI Trip Planner</div>
              <div className="text-night-400 text-xs font-body">Powered by LangGraph + Groq</div>
            </div>
          </div>
          <div className="flex items-center gap-2 text-night-400 text-sm">
            <Sparkles className="w-4 h-4 text-brand-400" />
            <span>Multi-Agent AI System</span>
          </div>
        </div>
      </header>

      {/* Hero */}
      <div className="relative z-10 max-w-4xl mx-auto px-8 pt-16 pb-8 text-center">
        <motion.h1 
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          className="font-display text-5xl md:text-6xl font-bold text-white mb-4"
        >
          Plan Your Perfect <br />
          <span className="gradient-text italic">Journey</span>
        </motion.h1>
        <motion.p 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.15 }}
          className="text-night-300 text-lg font-body max-w-2xl mx-auto"
        >
          10 specialized AI agents collaborate to craft your personalized trip  
          from flights and hotels to day-by-day itineraries and budget plans.
        </motion.p>
      </div>

      {/* Step indicator */}
      <div className="relative z-10 max-w-2xl mx-auto px-8 mb-8">
        <div className="flex items-center justify-center gap-2">
          {STEPS.map((s, i) => (
            <React.Fragment key={s.id}>
              <button
                onClick={() => step > s.id && setStep(s.id)}
                className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-body transition-all
                  ${step === s.id 
                    ? 'bg-brand-600 text-white font-semibold' 
                    : step > s.id 
                      ? 'bg-night-700 text-brand-300 cursor-pointer'
                      : 'bg-night-800 text-night-500'
                  }`}
              >
                <s.icon className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">{s.title}</span>
                <span className="sm:hidden">{s.id}</span>
              </button>
              {i < STEPS.length - 1 && (
                <div className={`h-px w-8 transition-colors ${step > s.id ? 'bg-brand-500' : 'bg-night-700'}`} />
              )}
            </React.Fragment>
          ))}
        </div>
      </div>

      {/* Form Card */}
      <div className="relative z-10 max-w-2xl mx-auto px-8 pb-16">
        <motion.div
          key={step}
          initial={{ opacity: 0, x: 30 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -30 }}
          transition={{ duration: 0.3 }}
          className="glass rounded-2xl p-8"
        >
          <div className="mb-6">
            <h2 className="font-display text-2xl font-bold text-white">{STEPS[step-1].title}</h2>
            <p className="text-night-400 text-sm mt-1">{STEPS[step-1].desc}</p>
          </div>

          {step === 1 && <Step1 form={form} set={set} />}
          {step === 2 && <Step2 form={form} set={set} />}
          {step === 3 && <Step3 form={form} set={set} />}
          {step === 4 && <Step4 form={form} set={set} toggleInterest={toggleInterest} />}

          {/* Navigation */}
          <div className="flex justify-between mt-8">
            <button
              onClick={() => setStep(s => s - 1)}
              disabled={step === 1}
              className="flex items-center gap-2 px-5 py-2.5 rounded-xl border border-night-600 text-night-300 
                         hover:border-night-500 hover:text-white transition-all disabled:opacity-30 disabled:cursor-not-allowed
                         font-body text-sm"
            >
              <ChevronLeft className="w-4 h-4" /> Back
            </button>

            {step < 4 ? (
              <button
                onClick={() => setStep(s => s + 1)}
                disabled={!canNext()}
                className="flex items-center gap-2 px-6 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-500 
                           text-white transition-all disabled:opacity-40 disabled:cursor-not-allowed
                           font-body font-semibold text-sm"
              >
                Next <ChevronRight className="w-4 h-4" />
              </button>
            ) : (
              <button
                onClick={handleSubmit}
                disabled={loading}
                className="flex items-center gap-2 px-6 py-2.5 rounded-xl font-body font-semibold text-sm
                           bg-gradient-to-r from-brand-600 to-purple-600 hover:from-brand-500 hover:to-purple-500
                           text-white transition-all disabled:opacity-60 shadow-lg shadow-brand-900/30"
              >
                {loading ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    Starting...
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4" /> Plan My Trip
                  </>
                )}
              </button>
            )}
          </div>
        </motion.div>
      </div>

      {/* Agent chips */}
      <div className="relative z-10 max-w-4xl mx-auto px-8 pb-12">
        <div className="text-center text-night-500 text-xs font-body mb-4">POWERED BY 10 SPECIALIZED AGENTS</div>
        <div className="flex flex-wrap justify-center gap-2">
          {[' Orchestrator', ' Input Validator', ' Weather', ' Transport', ' Hotel', 
            ' Places Explorer', ' Budget Optimizer', ' Itinerary Builder', ' Final Review', ' PDF Generator'].map(a => (
            <span key={a} className="px-3 py-1 bg-night-800 border border-night-700 rounded-full text-night-400 text-xs font-body">
              {a}
            </span>
          ))}
        </div>
      </div>
    </div>
  )
}

//  Step Components 

function InputField({ label, icon: Icon, ...props }) {
  return (
    <div>
      <label className="block text-night-300 text-sm font-body font-medium mb-1.5">{label}</label>
      <div className="relative">
        {Icon && <Icon className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-night-500" />}
        <input
          {...props}
          className={`w-full bg-night-800 border border-night-600 rounded-xl py-2.5 pr-4 text-white 
                     font-body text-sm placeholder-night-600 transition-colors hover:border-night-500
                     focus:border-brand-500 ${Icon ? 'pl-10' : 'pl-4'}`}
        />
      </div>
    </div>
  )
}

function SelectField({ label, options, value, onChange }) {
  return (
    <div>
      <label className="block text-night-300 text-sm font-body font-medium mb-1.5">{label}</label>
      <select
        value={value}
        onChange={e => onChange(e.target.value)}
        className="w-full bg-night-800 border border-night-600 rounded-xl py-2.5 px-4 text-white 
                   font-body text-sm focus:border-brand-500 transition-colors"
      >
        {options.map(o => (
          <option key={o} value={o} className="bg-night-800">{o.charAt(0).toUpperCase() + o.slice(1)}</option>
        ))}
      </select>
    </div>
  )
}

function Step1({ form, set }) {
  return (
    <div className="space-y-4">
      <InputField label="Your Name (optional)" icon={Users} type="text" placeholder="e.g. Priya Sharma"
        value={form.traveler_name} onChange={e => set('traveler_name', e.target.value)} />
      <InputField label="From (Source)" icon={MapPin} type="text" placeholder="e.g. Bangalore"
        value={form.source} onChange={e => set('source', e.target.value)} required />
      <InputField label="To (Destination)" icon={Plane} type="text" placeholder="e.g. Goa"
        value={form.destination} onChange={e => set('destination', e.target.value)} required />
    </div>
  )
}

function Step2({ form, set }) {
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <InputField label="Start Date" icon={Calendar} type="date"
          value={form.start_date} onChange={e => set('start_date', e.target.value)} required />
        <InputField label="End Date" icon={Calendar} type="date"
          value={form.end_date} onChange={e => set('end_date', e.target.value)} required />
      </div>
      <div className="grid grid-cols-2 gap-4">
        <InputField label="Number of Travelers" icon={Users} type="number" min="1" max="20"
          value={form.num_travelers} onChange={e => set('num_travelers', parseInt(e.target.value))} />
        <SelectField label="Travel Type" options={TRAVEL_TYPES}
          value={form.travel_type} onChange={v => set('travel_type', v)} />
      </div>
    </div>
  )
}

function Step3({ form, set }) {
  const currencies = ['INR', 'USD', 'EUR', 'GBP']
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-3 gap-4">
        <div className="col-span-2">
          <InputField label="Total Budget" icon={DollarSign} type="number" min="1000"
            value={form.budget} onChange={e => set('budget', parseInt(e.target.value))} />
        </div>
        <SelectField label="Currency" options={currencies}
          value={form.currency} onChange={v => set('currency', v)} />
      </div>
      
      <div>
        <label className="block text-night-300 text-sm font-body font-medium mb-2">Budget Tier</label>
        <div className="grid grid-cols-3 gap-2">
          {HOTEL_PREFS.map(p => (
            <button key={p}
              onClick={() => set('hotel_preference', p)}
              className={`py-2.5 rounded-xl text-sm font-body font-medium transition-all capitalize
                ${form.hotel_preference === p 
                  ? 'bg-brand-600 text-white border border-brand-500' 
                  : 'bg-night-800 text-night-400 border border-night-600 hover:border-night-500'}`}
            >
              {p === 'budget' ? ' Budget' : p === 'mid-range' ? ' Mid-range' : ' Luxury'}
            </button>
          ))}
        </div>
      </div>
      
      <SelectField label="Preferred Transport" options={TRANSPORT_PREFS}
        value={form.transport_preference} onChange={v => set('transport_preference', v)} />
    </div>
  )
}

function Step4({ form, set, toggleInterest }) {
  return (
    <div className="space-y-4">
      <SelectField label="Food Preference" options={FOOD_PREFS}
        value={form.food_preference} onChange={v => set('food_preference', v)} />
      
      <div>
        <label className="block text-night-300 text-sm font-body font-medium mb-2">
          Places of Interest <span className="text-night-500">(select all that apply)</span>
        </label>
        <div className="flex flex-wrap gap-2">
          {INTERESTS.map(interest => (
            <button key={interest}
              onClick={() => toggleInterest(interest)}
              className={`px-3 py-1.5 rounded-full text-xs font-body font-medium transition-all capitalize
                ${form.places_of_interest.includes(interest)
                  ? 'bg-brand-600 text-white'
                  : 'bg-night-800 text-night-400 border border-night-600 hover:border-night-500 hover:text-night-200'}`}
            >
              {interest}
            </button>
          ))}
        </div>
      </div>
      
      <div>
        <label className="block text-night-300 text-sm font-body font-medium mb-1.5">Special Requests</label>
        <textarea
          value={form.special_requests}
          onChange={e => set('special_requests', e.target.value)}
          rows={3}
          placeholder="Any specific requirements  wheelchair accessibility, pet-friendly, honeymoon, etc."
          className="w-full bg-night-800 border border-night-600 rounded-xl py-2.5 px-4 text-white 
                     font-body text-sm placeholder-night-600 focus:border-brand-500 transition-colors resize-none"
        />
      </div>
    </div>
  )
}

