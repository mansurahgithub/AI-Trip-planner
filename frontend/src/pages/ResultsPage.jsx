import React, { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { 
  Download, MapPin, Calendar, DollarSign, Hotel, Plane, Cloud,
  Star, Clock, ChevronDown, ChevronUp, ArrowLeft, Sun, Utensils,
  AlertTriangle, Package, Map, Sparkles, TrendingUp
} from 'lucide-react'
import { getFullPlan, getPdfUrl } from '../utils/api'

export default function ResultsPage() {
  const { sessionId } = useParams()
  const navigate = useNavigate()
  const [plan, setPlan] = useState(null)
  const [loading, setLoading] = useState(true)
  const [openDay, setOpenDay] = useState(1)
  const [error, setError] = useState(null)

  useEffect(() => {
    const load = async () => {
      try {
        const data = await getFullPlan(sessionId)
        setPlan(data)
      } catch (err) {
        setError(err.response?.data?.detail || 'Could not load plan')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [sessionId])

  if (loading) return (
    <div className="min-h-screen bg-night-950 flex items-center justify-center">
      <div className="text-center">
        <div className="w-12 h-12 border-2 border-brand-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        <p className="text-night-400 font-body">Loading your trip plan...</p>
      </div>
    </div>
  )

  if (error) return (
    <div className="min-h-screen bg-night-950 flex items-center justify-center">
      <div className="text-center">
        <AlertTriangle className="w-12 h-12 text-amber-400 mx-auto mb-4" />
        <p className="text-white font-body mb-2">{error}</p>
        <button onClick={() => navigate('/')} className="text-brand-400 text-sm hover:underline"> Plan a new trip</button>
      </div>
    </div>
  )

  const prefs = plan?.trip_preferences || {}
  const profile = plan?.user_profile || {}
  const weather = plan?.weather_data || {}
  const hotels = plan?.hotel_data || {}
  const transport = plan?.transport_data || {}
  const places = plan?.places_data || {}
  const budget = plan?.budget_summary || {}
  const itinerary = plan?.itinerary || {}
  const days = itinerary.days || []
  const final = plan?.final_plan || {}

  return (
    <div className="min-h-screen bg-night-950">
      
      {/* Hero Banner */}
      <div className="relative overflow-hidden bg-gradient-to-br from-night-900 via-brand-950 to-night-950 border-b border-night-800">
        <div className="absolute top-0 right-0 w-96 h-96 bg-brand-600 orb" />
        <div className="absolute bottom-0 left-20 w-64 h-64 bg-purple-600 orb" />
        
        <div className="relative z-10 max-w-6xl mx-auto px-6 py-12">
          <button
            onClick={() => navigate('/')}
            className="flex items-center gap-2 text-night-400 hover:text-white text-sm font-body mb-8 transition-colors"
          >
            <ArrowLeft className="w-4 h-4" /> Plan another trip
          </button>
          
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-6">
            <div>
              <div className="flex items-center gap-2 text-night-400 text-sm font-body mb-2">
                <MapPin className="w-4 h-4" />
                <span>{prefs.source}  {prefs.destination}</span>
              </div>
              <h1 className="font-display text-4xl md:text-5xl font-bold text-white mb-2">
                Your {prefs.destination} <br /><span className="gradient-text italic">Adventure</span>
              </h1>
              <div className="flex flex-wrap gap-3 mt-4">
                {[
                  ` ${prefs.trip_duration_days} Days`,
                  ` ${profile.num_travelers} Travelers`,
                  ` ${profile.travel_type?.charAt(0).toUpperCase() + profile.travel_type?.slice(1)}`,
                  ` Quality ${final.quality_score}/100`,
                ].map(tag => (
                  <span key={tag} className="px-3 py-1 bg-night-800/60 border border-night-700 rounded-full text-night-300 text-sm font-body">
                    {tag}
                  </span>
                ))}
              </div>
            </div>
            
            <a
              href={getPdfUrl(sessionId)}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-2.5 px-6 py-3.5 bg-gradient-to-r from-brand-600 to-purple-600 
                         hover:from-brand-500 hover:to-purple-500 text-white rounded-xl font-body font-semibold 
                         transition-all shadow-xl shadow-brand-900/40 w-fit"
            >
              <Download className="w-5 h-5" />
              Download PDF Report
            </a>
          </div>
        </div>
      </div>

      <div className="max-w-6xl mx-auto px-6 py-10 space-y-8">
        
        {/* Quick Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { icon: DollarSign, label: 'Total Budget', value: `${prefs.currency} ${prefs.budget?.toLocaleString()}`, color: 'from-emerald-600 to-teal-600' },
            { icon: TrendingUp, label: 'Estimated Cost', value: `${budget.currency} ${budget.total_estimated?.toLocaleString()}`, color: 'from-brand-600 to-blue-600' },
            { icon: DollarSign, label: 'Savings', value: `${budget.currency} ${Math.max(budget.savings || 0, 0)?.toLocaleString()}`, color: 'from-amber-600 to-orange-600' },
            { icon: Star, label: 'Plan Score', value: `${final.quality_score || 90}/100`, color: 'from-purple-600 to-pink-600' },
          ].map(stat => (
            <div key={stat.label} className="glass rounded-xl p-4">
              <div className={`w-8 h-8 bg-gradient-to-br ${stat.color} rounded-lg flex items-center justify-center mb-3`}>
                <stat.icon className="w-4 h-4 text-white" />
              </div>
              <div className="text-night-400 text-xs font-body">{stat.label}</div>
              <div className="text-white font-semibold font-body mt-0.5">{stat.value}</div>
            </div>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* Main Content - 2/3 */}
          <div className="lg:col-span-2 space-y-6">
            
            {/* Day-by-Day Itinerary */}
            <Section title=" Day-by-Day Itinerary" subtitle={`${days.length} days planned`}>
              <div className="space-y-3">
                {days.map(day => (
                  <div key={day.day} className="bg-night-800/50 border border-night-700 rounded-xl overflow-hidden">
                    <button
                      onClick={() => setOpenDay(openDay === day.day ? null : day.day)}
                      className="w-full flex items-center justify-between p-4 text-left"
                    >
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 bg-brand-600 rounded-lg flex items-center justify-center text-white font-bold font-mono text-sm">
                          {day.day}
                        </div>
                        <div>
                          <div className="text-white font-body font-semibold">{day.title}</div>
                          <div className="text-night-500 text-xs font-body">
                            Budget: {prefs.currency} {day.daily_budget?.toLocaleString()}
                          </div>
                        </div>
                      </div>
                      {openDay === day.day 
                        ? <ChevronUp className="w-4 h-4 text-night-400" />
                        : <ChevronDown className="w-4 h-4 text-night-400" />}
                    </button>
                    
                    {openDay === day.day && (
                      <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        className="px-4 pb-4 space-y-3 border-t border-night-700"
                      >
                        {[
                          { key: 'morning', label: 'Morning', emoji: '' },
                          { key: 'afternoon', label: 'Afternoon', emoji: '' },
                          { key: 'evening', label: 'Evening', emoji: '' },
                        ].map(({ key, label, emoji }) => {
                          const slot = day[key]
                          if (!slot) return null
                          return (
                            <div key={key} className="mt-3">
                              <div className="flex items-center gap-2 text-night-300 font-body font-semibold text-sm mb-1">
                                {emoji} {label}  {slot.time}
                              </div>
                              <div className="ml-6">
                                <div className="text-white font-body">{slot.activity}</div>
                                <div className="text-night-400 text-sm font-body">{slot.description}</div>
                                {slot.tips && (
                                  <div className="text-emerald-400 text-xs font-body mt-1"> {slot.tips}</div>
                                )}
                                <div className="text-night-500 text-xs font-body mt-1">
                                   {slot.duration}  ~{prefs.currency} {slot.cost_estimate?.toLocaleString()}
                                </div>
                              </div>
                            </div>
                          )
                        })}
                        
                        {day.meals && (
                          <div className="bg-night-900 rounded-lg p-3 mt-3">
                            <div className="flex items-center gap-1.5 text-amber-400 text-xs font-body font-semibold mb-2">
                              <Utensils className="w-3 h-3" /> Meals
                            </div>
                            <div className="space-y-1 text-xs font-body text-night-300">
                              <div> <strong>Breakfast:</strong> {day.meals.breakfast}</div>
                              <div> <strong>Lunch:</strong> {day.meals.lunch}</div>
                              <div> <strong>Dinner:</strong> {day.meals.dinner}</div>
                            </div>
                          </div>
                        )}
                      </motion.div>
                    )}
                  </div>
                ))}
              </div>
            </Section>

            {/* Budget Breakdown */}
            <Section title=" Budget Breakdown" subtitle="Detailed cost allocation">
              <div className="space-y-3">
                {budget.breakdown && Object.entries(budget.breakdown).map(([cat, val]) => (
                  <div key={cat}>
                    <div className="flex justify-between items-center mb-1">
                      <span className="text-night-300 font-body text-sm capitalize">{cat.replace('_', ' ')}</span>
                      <span className="text-white font-body text-sm font-medium">
                        {budget.currency} {val.amount?.toLocaleString()}
                        <span className="text-night-500 text-xs ml-1">({val.percentage}%)</span>
                      </span>
                    </div>
                    <div className="h-1.5 bg-night-800 rounded-full overflow-hidden">
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{ width: `${val.percentage}%` }}
                        transition={{ duration: 1, ease: 'easeOut' }}
                        className="h-full bg-gradient-to-r from-brand-500 to-purple-500 rounded-full"
                      />
                    </div>
                  </div>
                ))}
                
                <div className="grid grid-cols-2 gap-3 mt-4 pt-4 border-t border-night-700">
                  {[
                    { label: 'Per Person', val: budget.per_person },
                    { label: 'Per Day', val: budget.per_day },
                  ].map(item => (
                    <div key={item.label} className="bg-night-800 rounded-lg p-3 text-center">
                      <div className="text-night-400 text-xs font-body">{item.label}</div>
                      <div className="text-white font-semibold font-body">{budget.currency} {item.val?.toLocaleString()}</div>
                    </div>
                  ))}
                </div>
                
                {budget.money_saving_tips && (
                  <div className="mt-4">
                    <div className="text-night-300 text-sm font-body font-semibold mb-2"> Money-Saving Tips</div>
                    <ul className="space-y-1">
                      {budget.money_saving_tips.map((tip, i) => (
                        <li key={i} className="text-night-400 text-sm font-body"> {tip}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </Section>
          </div>

          {/* Sidebar - 1/3 */}
          <div className="space-y-5">
            
            {/* Weather */}
            <SideCard title=" Weather Forecast">
              <p className="text-night-300 text-sm font-body mb-3">{weather.general_climate}</p>
              <div className="space-y-2">
                {weather.forecasts?.slice(0, 5).map((f, i) => (
                  <div key={i} className="flex items-center justify-between text-sm font-body">
                    <span className="text-night-400 text-xs">{f.date?.slice(5) || `Day ${i+1}`}</span>
                    <span className="text-night-300 text-xs capitalize">{f.description}</span>
                    <span className="text-white text-xs">{Math.round(f.temp_min)}{Math.round(f.temp_max)}C</span>
                  </div>
                ))}
              </div>
            </SideCard>

            {/* Hotels */}
            <SideCard title=" Hotel Options">
              <div className="space-y-3">
                {hotels.options?.slice(0, 3).map((h, i) => {
                  const card = (
                    <div className={`p-2.5 rounded-lg transition-opacity ${h.source ? 'cursor-pointer hover:opacity-80' : ''} ${i === 0 ? 'bg-brand-950 border border-brand-800' : 'bg-night-800'}`}>
                      {i === 0 && <div className="text-brand-400 text-xs font-body font-semibold mb-1"> Recommended</div>}
                      <div className="text-white text-sm font-body font-medium leading-snug">{h.name}</div>
                      <div className="flex items-center justify-between mt-1">
                        <span className="text-amber-400 text-xs"> {h.rating}</span>
                        <span className="text-night-300 text-xs">{budget.currency} {h.price_per_night?.toLocaleString()}/night</span>
                      </div>
                      {h.amenities && (
                        <div className="text-night-500 text-xs font-body mt-1">{h.amenities.slice(0,3).join('  ')}</div>
                      )}
                      {h.source && <div className="text-brand-400 text-xs font-body mt-1 truncate"> {h.source.replace(/^https?:\/\//, '').split('/')[0]}</div>}
                    </div>
                  )
                  return h.source
                    ? <a key={i} href={h.source} target="_blank" rel="noopener noreferrer" className="block no-underline">{card}</a>
                    : <div key={i}>{card}</div>
                })}
              </div>
            </SideCard>

            {/* Flights */}
            <SideCard title=" Flight Options">
              <div className="space-y-2">
                {transport.outbound?.options?.slice(0, 3).map((f, i) => {
                  const card = (
                    <div className={`p-2.5 rounded-lg transition-opacity ${f.source ? 'cursor-pointer hover:opacity-80' : ''} ${i === 0 ? 'bg-emerald-950 border border-emerald-800' : 'bg-night-800'}`}>
                      {i === 0 && <div className="text-emerald-400 text-xs font-body font-semibold mb-1"> Best Option</div>}
                      <div className="text-white text-sm font-body font-medium">{f.airline}</div>
                      <div className="flex justify-between mt-1">
                        <span className="text-night-400 text-xs">{f.duration}</span>
                        <span className="text-night-300 text-xs font-semibold">{budget.currency} {f.total_price?.toLocaleString()}</span>
                      </div>
                      {f.source && <div className="text-brand-400 text-xs font-body mt-1 truncate"> {f.source.replace(/^https?:\/\//, '').split('/')[0]}</div>}
                    </div>
                  )
                  return f.source
                    ? <a key={i} href={f.source} target="_blank" rel="noopener noreferrer" className="block no-underline">{card}</a>
                    : <div key={i}>{card}</div>
                })}
              </div>
            </SideCard>

            {/* Top Attractions */}
            <SideCard title=" Top Attractions">
              <div className="space-y-2">
                {places.places?.slice(0, 6).map((p, i) => (
                  <div key={i} className="flex items-center gap-2">
                    <div className="w-1.5 h-1.5 bg-brand-500 rounded-full flex-shrink-0" />
                    <div className="flex-1 min-w-0">
                      <div className="text-night-200 text-sm font-body truncate">{p.name}</div>
                      <div className="text-night-500 text-xs font-body">{p.category}   {p.rating}</div>
                    </div>
                  </div>
                ))}
              </div>
            </SideCard>

            {/* Emergency Contacts */}
            {itinerary.emergency_contacts && (
              <SideCard title=" Emergency Contacts">
                <div className="space-y-2">
                  {Object.entries(itinerary.emergency_contacts).map(([k, v]) => (
                    <div key={k} className="flex justify-between items-center">
                      <span className="text-night-400 text-sm font-body capitalize">{k.replace('_', ' ')}</span>
                      <span className="text-red-400 font-mono font-bold text-sm">{v}</span>
                    </div>
                  ))}
                </div>
              </SideCard>
            )}

            {/* Download CTA */}
            <a
              href={getPdfUrl(sessionId)}
              target="_blank"
              rel="noopener noreferrer"
              className="block w-full text-center py-4 bg-gradient-to-r from-brand-600 to-purple-600
                         hover:from-brand-500 hover:to-purple-500 text-white rounded-xl font-body font-semibold
                         transition-all shadow-lg shadow-brand-900/30"
            >
              <Download className="w-4 h-4 inline mr-2" />
              Download Full PDF Report
            </a>
          </div>
        </div>

        {/* Packing List */}
        {itinerary.packing_checklist && (
          <Section title=" Packing Checklist" subtitle="Don't forget these essentials">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
              {itinerary.packing_checklist.map((item, i) => (
                <div key={i} className="flex items-center gap-2 text-sm font-body text-night-300">
                  <div className="w-4 h-4 border border-night-600 rounded flex-shrink-0" />
                  {item}
                </div>
              ))}
            </div>
          </Section>
        )}
      </div>
    </div>
  )
}

function Section({ title, subtitle, children }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="glass rounded-2xl p-6"
    >
      <div className="mb-4">
        <h2 className="font-display text-xl font-semibold text-white">{title}</h2>
        {subtitle && <p className="text-night-500 text-sm font-body mt-0.5">{subtitle}</p>}
      </div>
      {children}
    </motion.div>
  )
}

function SideCard({ title, children }) {
  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      className="glass rounded-xl p-4"
    >
      <h3 className="font-body font-semibold text-white text-sm mb-3">{title}</h3>
      {children}
    </motion.div>
  )
}

