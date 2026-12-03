const dateFormat = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Seoul', dateStyle: 'short' });

export function todayInSeoul() {
  return dateFormat.format(new Date());
}
