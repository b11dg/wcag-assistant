import { IconAccessible } from '@tabler/icons-react'
import { Link } from 'react-router-dom'

interface LogoProps {
  label: string
}

export function Logo({ label }: LogoProps) {
  return (
    <Link to="/" className="brand-link">
      <span className="brand-mark" aria-hidden="true">
        <IconAccessible size={22} stroke={2.2} />
      </span>
      <span className="brand-word">{label}</span>
    </Link>
  )
}
