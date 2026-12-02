import { AppstoreOutlined, FolderOpenOutlined, PictureOutlined } from '@ant-design/icons'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { HomeRecentCanvases } from './HomeRecentCanvases'
import { HomeProjectProgress } from './HomeProjectProgress'
import { HomeRecentAssets } from './HomeRecentAssets'
import { HomeRecentSessions } from './HomeRecentSessions'
import './home.css'

export default function HomePage() {
  const { t } = useTranslation('layout')
  return <div className="home-page">
    <section className="home-production" aria-labelledby="home-production-title">
      <h1 id="home-production-title" className="home-title">{t('productionHome.title')}</h1>
      <div className="home-production-actions">
        <Link className="home-production-primary" to="/projects"><FolderOpenOutlined aria-hidden="true" />{t('menu.projects')}</Link>
        <Link to="/canvases"><AppstoreOutlined aria-hidden="true" />{t('menu.canvases')}</Link>
        <Link to="/assets"><PictureOutlined aria-hidden="true" />{t('productionHome.assets')}</Link>
      </div>
    </section>
    <HomeRecentCanvases />
    <div className="home-activity-grid">
      <HomeProjectProgress />
      <HomeRecentSessions />
    </div>
    <HomeRecentAssets />
  </div>
}
