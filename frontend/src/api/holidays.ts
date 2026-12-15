import { api } from '@/api/client'

/** A weekday off with pay; it costs the employee no leave. */
export interface PublicHoliday {
  day: string
  name: string
}

export const holidaysApi = {
  async list(year: number): Promise<PublicHoliday[]> {
    const { data } = await api.get<PublicHoliday[]>('/api/holidays', { params: { year } })
    return data
  },

  async add(input: PublicHoliday): Promise<PublicHoliday> {
    const { data } = await api.post<PublicHoliday>('/api/holidays', input)
    return data
  },

  async remove(day: string): Promise<void> {
    await api.delete(`/api/holidays/${day}`)
  },
}
