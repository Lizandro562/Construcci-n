public class Equipo {

    private String codigo;
    private String descripcion;
    private boolean disponible;

    public Equipo(String codigo, String descripcion) {
        this.codigo = codigo;
        this.descripcion = descripcion;
        this.disponible = true;
    }

    public String getCodigo() {
        return codigo;
    }

    public String getDescripcion() {
        return descripcion;
    }

    public String consultarEstado() {
        if (disponible) {
            return "Disponible";
        } else {
            return "Prestado";
        }
    }

    public boolean prestar() {
        if (disponible) {
            disponible = false;
            return true;
        } else {
            return false;
        }
    }

    public boolean devolver() {
        if (!disponible) {
            disponible = true;
            return true;
        } else {
            return false;
        }
    }
}