public class Libro {
    private String titulo;
    private String autor;
    private boolean disponible;

    public Libro(String titulo, String autor) {
        this.titulo = titulo;
        this.autor = autor;
        this.disponible = true;
    }
      public boolean prestar() {
        if (!disponible) {
            return false;
        }
        disponible = false;
        return true;
    }
    public boolean devolver() {
        if (disponible) {
            return false;
        }
        disponible = true;
        return true;
    }
    public void mostrarInfo() {
        System.out.println("Título: " + titulo);
        System.out.println("Autor: " + autor);
        System.out.println("Disponible: " + disponible);
    }
      public class Main {
        public static void main(String[] args) {
            Libro libro = new Libro("Introducción a Java", "Autor de ejemplo");
            libro.mostrarInfo();
            System.out.println("Primer préstamo: " + libro.prestar());
            System.out.println("Segundo préstamo: " + libro.prestar());
            System.out.println("Devolución: " + libro.devolver());
            libro.mostrarInfo();
        }
    }
}
