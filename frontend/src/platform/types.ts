export type Phase = 'draft' | 'scheduled' | 'voting' | 'closed' | 'published'

export type Season = {
  title: string
  opens_at: string
  closes_at: string
  results_available_at: string
  timezone: string
  state: Phase
  server_time: string
  telegram: boolean
  telegram_bot_username: string
}

export type User = { name: string; admin: boolean; can_vote: boolean }
export type Session = {
  user: User | null
  welcome?: { id: string; text: string } | null
}
export type Bonus = {
  eligible: boolean
  completed: number
  total: number
  video_url: string | null
}

export type Nominee = {
  id: number
  title: string
  description: string
  kind: 'image' | 'video'
  media_url: string
  poster_url: string | null
  position: number
}

export type FrameStyle = 'aqua' | 'mint' | 'pearl' | 'none'
export type FrameSettings = { style: FrameStyle; follows_cursor: boolean }
export const defaultNominationFrame: FrameSettings = {
  style: 'aqua',
  follows_cursor: true,
}

export type Ballot = { place: number; nominee_id: number }[]

export type Nomination = {
  id: number
  title: string
  description: string
  icon_url: string | null
  frame?: FrameSettings
  position: number
  nominees: Nominee[]
  vote: number | null
  ballot: Ballot
  icon_status?: 'queued' | 'running' | 'ready' | 'failed'
  icon_subject?: string
  generated_icon_url?: string | null
}

export type Overview = { season: Season; nominations: Nomination[] }

export type SuggestionsPage = {
  items: { id: number; text: string; author: string; created_at: string }[]
  next_before: number | null
}

export type Result = {
  id: number
  title: string
  icon_url: string | null
  winners: Nominee[]
  podium: (Nominee & {
    rank: number
    votes: number
    points: number
    first_places: number
  })[]
  totals: {
    id: number
    title: string
    votes: number
    points: number
    first_places: number
  }[]
}

export type Invite = {
  id: number
  label: string
  revoked: boolean
  claimed_at: string | null
  url?: string
}
