import { useEffect, useRef, useState } from 'react'
import { searchSongs } from './api'
import './App.css'

const asset = (name) => `${import.meta.env.BASE_URL}ui/${name}.png`

function Modal({ children, onClose, title, eyebrow, fullscreen = false }) {
  const ref = useRef(null)
  useEffect(() => {
    const dialog = ref.current
    if (!dialog.open) dialog.showModal()
  }, [])
  return (
    <dialog ref={ref} className={`modal ${fullscreen ? 'fullscreen' : ''}`}
      aria-labelledby="modal-title" onClose={onClose}
      onClick={(event) => { if (event.target === event.currentTarget) ref.current.close() }}>
      <div className="modal-content">
        <p className="eyebrow">{eyebrow}</p>
        <div className="modal-title-row">
          <h2 id="modal-title">{title}</h2>
          <button type="button" className="close-button" aria-label="Закрыть" onClick={() => ref.current.close()}>×</button>
        </div>
        {children}
      </div>
    </dialog>
  )
}

function App() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [status, setStatus] = useState('idle')
  const [selectedSong, setSelectedSong] = useState(null)
  const [showAbout, setShowAbout] = useState(false)
  const loading = status === 'loading'

  async function handleSearch(event) {
    event.preventDefault()
    if (!query.trim() || loading) return
    setStatus('loading')
    setResults([])
    try {
      const songs = await searchSongs(query.trim())
      setResults(songs.slice(0, 5))
      setStatus('done')
    } catch {
      setStatus('error')
    }
  }

  return (
    <div className="app">
      <header className="header">
        <button className="about-button" onClick={() => setShowAbout(true)}>О проекте</button>
      </header>
      <main className="main">
        <img className="brand-logo" src={`${import.meta.env.BASE_URL}logo gta.png`} alt="Grant Them Author" draggable={false} />
        <p className="tagline">НАЙТИ НУЖНУЮ ПЕСНЮ ТЕПЕРЬ ЛЕГКО</p>
        <form className="search-bar" onSubmit={handleSearch}>
          <div className="search-inner">
            <div className="input-wrapper">
              <svg className="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg>
              <input aria-label="Фрагмент текста песни" placeholder="Введите фрагмент текста песни..." value={query} onChange={(e) => setQuery(e.target.value)} maxLength={500} required />
            </div>
            <button type="submit" className="search-button" disabled={loading || !query.trim()} aria-label={loading ? 'Идёт поиск' : 'Поиск'}>
              <img src={asset('search-button')} alt="" draggable={false}/>
            </button>
          </div>
        </form>
        <div className="search-status" role="status" aria-live="polite">
          {loading && <p className="status-message"><span className="spinner"/> Ищем вашу песню...</p>}
          {status === 'error' && <p className="status-message">Не удалось выполнить поиск. Попробуйте ещё раз.</p>}
          {status === 'done' && results.length === 0 && <p className="status-message">Совпадений не найдено. Попробуйте другой фрагмент.</p>}
        </div>
        {status === 'done' && results.length > 0 && (
          <section className="results-panel" aria-labelledby="results-title">
            <h2 className="results-heading" id="results-title"><img src={asset('results-heading')} alt="ТОП-5 СОВПАДЕНИЙ" draggable={false}/></h2>
            <div className="song-list">
              {results.map((song, index) => (
                <button type="button" className="song-row" key={song.id ?? index} onClick={() => setSelectedSong(song)} aria-label={`Открыть текст песни ${song.title}, ${song.artist}`}>
                  <span className="rank">{index + 1}</span>
                  <span className="song-info"><span className="song-title">{song.title}</span><span className="song-artist">{song.artist}{song.year ? ` · ${song.year}` : ''}</span></span>
                </button>
              ))}
            </div>
          </section>
        )}
      </main>
      {selectedSong && <Modal fullscreen title={selectedSong.title} eyebrow="ТЕКСТ ПЕСНИ" onClose={() => setSelectedSong(null)}>
        <p className="song-meta">{selectedSong.artist}{selectedSong.year ? ` · ${selectedSong.year}` : ''}</p>
        <div className="lyrics">{selectedSong.lyrics || 'Текст песни недоступен.'}</div>
        <button className="primary-button" onClick={() => setSelectedSong(null)}>Вернуться к поиску</button>
      </Modal>}
      {showAbout && <Modal title="Grant Them Author" eyebrow="О ПРОЕКТЕ" onClose={() => setShowAbout(false)}>
        <p>Веб-сервис для поиска песен по неточным или забытым фрагментам текста на английском языке.</p>
        <div className="stats"><div><strong>90 000</strong>Песен в корпусе</div><div><strong>ТОП-5</strong>Совпадений</div></div>
        <h3>Как это работает?</h3><p>FastText и TF-IDF используются для формирования векторов песен и запроса, а косинусное сходство — для отбора наиболее подходящих результатов.</p>
      </Modal>}
    </div>
  )
}
export default App
