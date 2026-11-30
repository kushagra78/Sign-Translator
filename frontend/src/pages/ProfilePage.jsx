import React, { useEffect, useState } from 'react'
import { CheckCircle2, KeyRound, Save, User } from 'lucide-react'
import Layout from '../components/Layout'
import { authApi } from '../services/api'
import { useAuth } from '../context/AuthContext'

const AVATAR_COLORS = ['#2563EB', '#1D4ED8', '#0284C7', '#0F766E', '#4F46E5']

export default function ProfilePage() {
  const { user, stats, refreshUser, updateUser } = useAuth()
  const [form, setForm] = useState({
    full_name: '',
    bio: '',
    preferred_language: 'ASL',
    avatar_color: '#2563EB',
  })
  const [pwForm, setPwForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  })
  const [profileMsg, setProfileMsg] = useState('')
  const [pwMsg, setPwMsg] = useState('')
  const [pwError, setPwError] = useState('')

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  useEffect(() => {
    if (user) {
      setForm({
        full_name: user.full_name || '',
        bio: user.bio || '',
        preferred_language: user.preferred_language || 'ASL',
        avatar_color: user.avatar_color || '#2563EB',
      })
    }
  }, [user])

  const handleSaveProfile = async (e) => {
    e.preventDefault()
    setProfileMsg('')
    const res = await authApi.updateProfile(form)
    updateUser(res.user)
    setProfileMsg('Profile updated successfully.')
  }

  const handlePasswordChange = async (e) => {
    e.preventDefault()
    setPwMsg('')
    setPwError('')
    if (pwForm.new_password !== pwForm.confirm_password) {
      setPwError('New passwords do not match.')
      return
    }
    try {
      await authApi.changePassword({
        current_password: pwForm.current_password,
        new_password: pwForm.new_password,
      })
      setPwMsg('Password updated successfully.')
      setPwForm({ current_password: '', new_password: '', confirm_password: '' })
    } catch (err) {
      setPwError(err.message || 'Could not update password.')
    }
  }

  return (
    <Layout
      title="User Profile"
      subtitle="Manage your personal preferences, account security, and translation activity"
    >
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Profile Summary */}
        <div className="card-surface p-6 space-y-5">
          <div className="flex items-center gap-4">
            <div
              className="flex h-16 w-16 items-center justify-center rounded-2xl text-xl font-extrabold text-white shadow-sm"
              style={{ backgroundColor: form.avatar_color }}
            >
              {(user?.full_name || 'SB')
                .split(' ')
                .map((p) => p[0])
                .join('')
                .slice(0, 2)
                .toUpperCase()}
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-900">{user?.full_name}</h2>
              <p className="text-sm text-slate-500">{user?.email}</p>
              <span className="mt-1 inline-block rounded-md bg-brand-50 px-2 py-0.5 text-xs font-semibold uppercase text-brand-700">
                {user?.role}
              </span>
            </div>
          </div>

          <div className="border-t border-slate-100 pt-4 space-y-2.5 text-sm">
            <div className="flex justify-between">
              <span className="text-slate-500">Saved Translations</span>
              <span className="font-bold text-slate-900">{stats?.total_translations ?? 0}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Signs Translated</span>
              <span className="font-bold text-slate-900">{stats?.total_signs_translated ?? 0}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Webcam Recognitions</span>
              <span className="font-bold text-slate-900">{stats?.total_recognitions ?? 0}</span>
            </div>
          </div>
        </div>

        {/* Profile Edit Form */}
        <div className="card-surface p-6 lg:col-span-2 space-y-8">
          <form onSubmit={handleSaveProfile} className="space-y-4">
            <div className="flex items-center gap-2 text-slate-900">
              <User className="h-5 w-5 text-brand-600" />
              <h3 className="text-base font-bold">Profile Details</h3>
            </div>

            {profileMsg && (
              <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">
                <CheckCircle2 className="h-4 w-4" />
                {profileMsg}
              </div>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-sm font-medium text-slate-700">Full Name</label>
                <input
                  type="text"
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  className="mt-1.5 w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700">Preferred Sign Language</label>
                <select
                  value={form.preferred_language}
                  onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
                  className="mt-1.5 w-full rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
                >
                  <option value="ASL">American Sign Language (ASL)</option>
                  <option value="ASL-Fingerspelling">ASL Fingerspelling</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700">Bio / Learning Goals</label>
              <textarea
                rows={3}
                value={form.bio}
                onChange={(e) => setForm({ ...form, bio: e.target.value })}
                className="mt-1.5 w-full rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">Avatar Accent</label>
              <div className="flex gap-2.5">
                {AVATAR_COLORS.map((color) => (
                  <button
                    key={color}
                    type="button"
                    onClick={() => setForm({ ...form, avatar_color: color })}
                    className={`h-8 w-8 rounded-full transition ${
                      form.avatar_color === color ? 'ring-2 ring-offset-2 ring-brand-600 scale-110' : ''
                    }`}
                    style={{ backgroundColor: color }}
                  />
                ))}
              </div>
            </div>

            <button type="submit" className="btn-primary">
              <Save className="h-4 w-4" />
              Save Profile Changes
            </button>
          </form>

          {/* Change Password */}
          <form onSubmit={handlePasswordChange} className="border-t border-slate-100 pt-6 space-y-4">
            <div className="flex items-center gap-2 text-slate-900">
              <KeyRound className="h-5 w-5 text-brand-600" />
              <h3 className="text-base font-bold">Change Password</h3>
            </div>

            {pwMsg && (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-xs font-medium text-emerald-800">
                {pwMsg}
              </div>
            )}
            {pwError && (
              <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-xs font-medium text-red-700">
                {pwError}
              </div>
            )}

            <div className="grid gap-4 sm:grid-cols-3">
              <input
                type="password"
                required
                placeholder="Current password"
                value={pwForm.current_password}
                onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
                className="rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
              />
              <input
                type="password"
                required
                minLength={6}
                placeholder="New password"
                value={pwForm.new_password}
                onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
                className="rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
              />
              <input
                type="password"
                required
                minLength={6}
                placeholder="Confirm new password"
                value={pwForm.confirm_password}
                onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })}
                className="rounded-xl border border-slate-200 px-3.5 py-2.5 text-sm focus:border-brand-500 focus:outline-none"
              />
            </div>

            <button type="submit" className="btn-secondary">
              Update Password
            </button>
          </form>
        </div>
      </div>
    </Layout>
  )
}
