import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { runBlindTime } from '../api'
import ModeToggle from '../components/ModeToggle'
import HitsDisplay from '../components/HitsDisplay'
import HintPanel from '../components/HintPanel'
import ExamplesPanel from '../components/ExamplesPanel'
import { CHALLENGE_DETAILS } from '../data/challengeData'

export default function BlindTime({ mode, setMode }) {
  const challenge = CHALLENGE_DETAILS['blind-time']
  const [email, setEmail] = useState('MARY.SMITH@sakilacustomer.org')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [lastSubmittedEmail, setLastSubmittedEmail] = useState('MARY.SMITH
