public class Main {
    public static void main(String[] args) {

        // Registrar un equipo creando un objeto
        Equipo equipo = new Equipo("LAP001", "Laptop Lenovo");

        System.out.println("DATOS DEL EQUIPO");
        System.out.println("Codigo: " + equipo.getCodigo());
        System.out.println("Descripcion: " + equipo.getDescripcion());
        System.out.println("Estado inicial: " + equipo.consultarEstado());

        // Prueba 1: prestamo exitoso
        System.out.println("\nPRUEBA 1: PRIMER PRESTAMO");

        if (equipo.prestar()) {
            System.out.println("Prestamo exitoso.");
        } else {
            System.out.println("Prestamo rechazado: equipo ya prestado.");
        }

        System.out.println("Estado: " + equipo.consultarEstado());

        // Prueba 2: prestamo rechazado
        System.out.println("\nPRUEBA 2: SEGUNDO PRESTAMO");

        if (equipo.prestar()) {
            System.out.println("Prestamo exitoso.");
        } else {
            System.out.println("Prestamo rechazado: equipo ya prestado.");
        }

        System.out.println("Estado: " + equipo.consultarEstado());

        // Prueba 3: devolucion
        System.out.println("\nPRUEBA 3: DEVOLUCION");

        if (equipo.devolver()) {
            System.out.println("Devolucion exitosa.");
        } else {
            System.out.println("Devolucion rechazada: equipo ya disponible.");
        }

        System.out.println("Estado final: " + equipo.consultarEstado());
    }
}
