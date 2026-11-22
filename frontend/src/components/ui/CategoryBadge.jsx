import { categoryMeta } from '../../lib/category.js';

/* value: kategori (string enum) atau skor (number). */
export default function CategoryBadge({ value }) {
  const { label, cls } = categoryMeta(value);
  return <span className={`pill ${cls}`}>{label}</span>;
}
