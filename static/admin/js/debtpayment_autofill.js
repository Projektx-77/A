django.jQuery(function($){
    $('#id_shop').change(function(){
        var shopId = $(this).val();
        if (!shopId) return;

        $.ajax({
            url: "/admin/glawnoe/shop/" + shopId + "/json/",
            type: "GET",
            success: function(data){
                $('#id_coa_code').val(data.coa_code);
                $('#id_current_debt').val(data.debt);
            }
        });
    });
});
