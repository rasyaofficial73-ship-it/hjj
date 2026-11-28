
document.addEventListener("DOMContentLoaded", function () {

    // Konfirmasi sebelum menghapus laporan
    const forms = document.querySelectorAll(
        "form[data-confirm]"
    );

    forms.forEach(function (form) {

        form.addEventListener("submit", function (event) {

            const pesan = form.getAttribute("data-confirm");

            const yakin = confirm(pesan);

            if (!yakin) {
                event.preventDefault();
            }

        });

    });

});
