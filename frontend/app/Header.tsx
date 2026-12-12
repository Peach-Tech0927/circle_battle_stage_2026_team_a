import { NavLink } from "react-router";

export function Header() {
  return (
    <header>
      <p>対面活動 bot</p>
      <nav>
        <NavLink to="/check">活動一覧</NavLink>
        <NavLink to="/register">日程登録</NavLink>
        <NavLink to="/adjust">日程調整</NavLink>
      </nav>
    </header>
  );
}
