import React, { useState } from 'react'
import { Routes, Route } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import HomePage from './pages/HomePage'
import PlanningPage from './pages/PlanningPage'
import ResultsPage from './pages/ResultsPage'

export default function App() {
  return (
    <>
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: '#1e293b',
            color: '#f1f5f9',
            border: '1px solid rgba(148,163,184,0.15)',
            fontFamily: "'DM Sans', sans-serif",
          },
        }}
      />
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/planning/:sessionId" element={<PlanningPage />} />
        <Route path="/results/:sessionId" element={<ResultsPage />} />
      </Routes>
    </>
  )
}
