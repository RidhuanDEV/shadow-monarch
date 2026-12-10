const rows = [
  { id: 1, name: "Arabica 250g", stock: 12, price: 85000 },
  { id: 2, name: "Robusta 250g", stock: 4, price: 62000 },
];

export function Dashboard() {
  return (
    <div style={{ width: 1200 }}>
      <table>
        <thead><tr><th>Product</th><th>Stock</th><th>Price</th><th></th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}><td>{r.name}</td><td>{r.stock}</td><td>{r.price}</td><td><button>Edit</button></td></tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
