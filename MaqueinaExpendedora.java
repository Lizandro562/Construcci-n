class MaquinaExpendedora {
    private String producto;
    private float precio;
    private int stock;
    private float SaldoIntregado;

    public MaquinaExpendedora(String producto, float precio, int stock) {
        if (precio <= 0 || stock < 0) {
            throw new IllegalArgumentException( " El precio debe ser positivo y el stock no puede ser negativo");
        }
        this.producto = producto;
        this.precio = precio;
        this.stock = stock;
        this.SaldoIntregado = 0;
        
    }
    public boolean IngresarDinero(float monto) {
        if (monto <= 0) {
            return false;
        }
        SaldoIntregado += monto;
        return true;
    }
    public boolean comprar() {
        if (stock <= 0 || SaldoIntregado < precio) {
            return false;
        }
        stock --;
        SaldoIntregado -= precio;
        return true;
    }
    public float devolverSaldo() {
        float dineroDevuelto = SaldoIntregado;
        SaldoIntregado = 0;
        return dineroDevuelto;
    }
    public boolean reponer(int cantidad) {
        if(cantidad <= 0) {
            return false;
        }
        stock += cantidad;
        return true;
    }
    public void mostrarInfo() {
        System.out.println("Producto : " + producto);
        System.out.println("Precio : " + precio);
        System.out.println("Stock : " + stock);
        System.out.println("Saldo Ingresado: " + SaldoIntregado);
    }
}
