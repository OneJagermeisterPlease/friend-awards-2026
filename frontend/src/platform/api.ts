const messages: Record<string, string> = {
  bonus_locked: 'Заполни топ-3 во всех номинациях, чтобы открыть бонус.',
  bonus_video_invalid:
    'Загрузи MP4 с H.264 и AAC или WebM с VP8/VP9/AV1 и Opus/Vorbis, до 50 МБ.',
  access_denied:
    'Привет, я Еж Еблан, но меня админят не ебланы - тебе заходить сюда нельзя',
  access_missing: 'Участник уже удалён из списка. Обновите страницу.',
  username_invalid:
    'Укажите Telegram-юзернейм: от 3 до 32 букв, цифр или подчёркиваний.',
  username_exists: 'Этот юзернейм уже в списке.',
  rate_limited: 'Ёж просит передохнуть минуту. Затем попробуйте снова.',
  admin_required: 'Этот раздел доступен организатору.',
  admin_login_unavailable: 'Вход в админку ещё не настроен.',
  admin_token_invalid: 'Неверный токен. Проверьте его и попробуйте ещё раз.',
  audio_failed:
    'Не удалось прочитать аудиофайл. Попробуйте сохранить его в MP3.',
  audio_invalid: 'Загрузите аудиофайл MP3, WAV, OGG, OPUS, M4A или FLAC.',
  close_before_results_date:
    'Голосование должно завершиться не раньше 25 декабря 2026 года, 00:00 по Москве.',
  close_in_past: 'Укажите дату окончания голосования в будущем.',
  event_draft: 'Организатор ещё готовит номинации.',
  event_locked: 'Состав премии зафиксирован после открытия голосования.',
  file_too_large: 'Файл превышает лимит 50 МБ.',
  icon_in_progress: 'Иконка уже в очереди.',
  icon_not_ready: 'Иконка ещё не готова.',
  image_invalid: 'Загрузите изображение JPEG, PNG или WebP.',
  invite_invalid:
    'Приглашение отозвано или уже использовано другим участником.',
  invalid_origin: 'Откройте премию по исходному адресу и повторите действие.',
  login_cancelled: 'Вход отменён. Чтобы попробовать снова, нажми кнопку входа.',
  login_expired: 'Время на вход истекло. Попробуйте ещё раз.',
  media_required: 'Выберите файл.',
  nominee_missing: 'Претендент не найден.',
  nominees_required: 'Добавьте хотя бы одну номинацию с двумя претендентами.',
  nomination_missing: 'Номинация недоступна.',
  quote_not_configured: 'Для генерации цитат нужен ключ OpenRouter.',
  quote_rate_limited:
    'OpenRouter временно ограничил генерацию. Попробуйте позже или заполните описание вручную.',
  quote_unavailable:
    'Не удалось сгенерировать цитату. Повторите попытку или заполните описание вручную.',
  results_hidden: 'Итоги пока не открыты.',
  sign_in_required: 'Войдите, чтобы продолжить.',
  telegram_start_required: 'Сначала напиши боту /start, затем повтори вход.',
  telegram_failed: 'Telegram не подтвердил вход. Попробуйте ещё раз.',
  telegram_required: 'Войдите через Telegram, чтобы проголосовать.',
  telegram_unavailable: 'Вход через Telegram ещё не настроен.',
  title_required: 'Укажите название.',
  video_failed: 'Не удалось обработать ролик. Попробуйте сохранить его в MP4.',
  video_invalid: 'Загрузите ролик в MP4, MOV или WebM.',
  voting_closed: 'Сейчас голоса не принимаются.',
  voting_in_progress: 'Опубликовать итоги можно после дедлайна.',
  wrong_nominee: 'Этот претендент из другой номинации.',
}

export function messageFor(code: string) {
  return messages[code] ?? 'Не удалось выполнить запрос. Попробуйте ещё раз.'
}

export async function api<T>(
  url: string,
  init?: RequestInit,
  onResponse?: (response: Response) => void,
): Promise<T> {
  const response = await fetch(url, init)
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({}))
    if (Array.isArray(detail)) {
      throw new Error('Проверьте обязательные поля, длину текста и даты.')
    }
    throw new Error(messageFor(typeof detail === 'string' ? detail : ''))
  }
  onResponse?.(response)
  return response.status === 204 ? (undefined as T) : response.json()
}

export function json(method: string, value: unknown): RequestInit {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(value),
  }
}

export function errorText(error: unknown) {
  if (error instanceof TypeError)
    return 'Нет связи с сервером. Попробуйте ещё раз.'
  return error instanceof Error ? error.message : messageFor('')
}
