import React from 'react'
import { api } from '../api'

export default function Login() {
  return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="card max-w-md w-full text-center space-y-6">
        <div>
          <h1 className="text-3xl font-bold">RememberX</h1>
          <p className="text-slate-400 mt-2">Menaxhim detyrash si Remember The Milk, me punë në ekip.</p>
        </div>
        <button className="btn btn-primary w-full" onClick={() => api.googleLogin()}>
          Vazhdo me Google
        </button>
        <p className="text-xs text-slate-500">Pas hyrjes do të ridrejtoheni te aplikacioni.</p>
      </div>
    </div>
  )
}
