from oracle.select import OraSelect


class Select(OraSelect):
    sql_text = """
        select
            cliente.idcliente,
            cliente.nombre,
            cast(cliente.estado as number(2)) estado,
            cliente.cif,
            cliente.razon_social,
            cliente.observaciones,
            cliente.idclidir_postal,
            cliente.idclidir_fiscal,
            cliente.idclidir_sistema,
            cliente.idregimen_fiscal,
            cliente.idttarifa,
            cliente.idforma_pago,
            cliente.idcanal_conocimiento,
            cliente.idtcliente,
            cliente.idtsector,
            cliente.idagente_comercial,
            cliente.idcomercial,
            cliente.idpais,
            agente_comercial.nombre agente_nombre,
            tsector.descripcion tactividad_descripcion,
            empleado_comercial.nombre_y_apellido comercial_nombre,
            zona.descripcion zona_descripcion,
            cliente.ididioma,
            tdireccion.descripcion tdireccion_descripcion,
            pais.descripcion pais_descripcion,
            tvia.descripcion tvia_descripcion,
            forma_pago.descripcion forma_pago_descripcion,
            cliente_direccion.calle,
            cliente_direccion.cp,
            cliente_direccion.num,
            cliente_direccion.localidad,
            cliente_direccion.latitud,
            cliente_direccion.longitud,
            cliente_direccion.idcliente_direccion,
            pkg_comercial_mov.dame_direccion(
                cliente_direccion.idcliente_direccion) cliente_direccion,
            cliente_direccion_postal.idcliente_direccion idcliente_direccion_postal,
            pkg_comercial_mov.dame_direccion(
                cliente_direccion_postal.idcliente_direccion) cliente_direccion_postal,
            pkg_cliente_cuenta_mov.iban_principal_cliente(cliente.idcliente) iban_principal,
            pkg_cliente_cuenta_mov.idcuenta_principal_cliente(
                cliente.idcliente) as idcliente_cuenta_principal,
            pkg_representante_mov.idrep_principal_cliente(
                cliente.idcliente) as idrepresentante_principal,
            pkg_representante_mov.nombrerep_principal_cli(
                cliente.idcliente) as nombre_representante_principal,
            canal_conocimiento.descripcion canal_conocimiento_descripcion,
            idioma.descripcion idioma_descripcion
        from cliente
            inner join forma_pago on cliente.idforma_pago = forma_pago.idforma_pago
            inner join idioma on cliente.ididioma = idioma.ididioma
            left outer join agente_comercial on cliente.idagente_comercial = agente_comercial.idagente_comercial
            left outer join tsector on cliente.idtsector = tsector.idtsector
            left outer join comercial on cliente.idcomercial = comercial.idcomercial
            left outer join empleado empleado_comercial on comercial.idempleado = empleado_comercial.idempleado
            left outer join cliente_direccion on cliente.idclidir_fiscal = cliente_direccion.idcliente_direccion
            left outer join cliente_direccion cliente_direccion_postal
              on cliente.idclidir_postal = cliente_direccion_postal.idcliente_direccion
            left outer join zona on cliente_direccion.idzona_tecnico = zona.idzona
            left outer join tdireccion on cliente_direccion.idtdireccion = tdireccion.idtdireccion
            left outer join pais on cliente_direccion.idpais = pais.idpais
            left outer join tvia on cliente_direccion.idtvia = tvia.idtvia
            left outer join canal_conocimiento on canal_conocimiento.idcanal_conocimiento = cliente.idcanal_conocimiento
        where 1 = 1
            {__filter__}
        {__sorter__}
    """
    filter_desc = [
        {
            'field': 'idcliente',
            'type': 'number',
            'db_field': 'cliente.idcliente',
            'description': 'ID del cliente específico a buscar'
        },
        {
            'field': 'estado',
            'type': 'number',
            'db_field': 'cliente.estado',
            'description': 'Estado del cliente: 1=activo, 0=inactivo',
            'enum': [0, 1]
        },
        {
            'field': 'nombre',
            'type': 'string',
            'db_field': 'cliente.nombre',
            'linguistic': True,
            'description': 'Nombre del cliente (búsqueda parcial, case-insensitive)'
        },
        {
            'field': 'razon_social',
            'type': 'string',
            'db_field': 'cliente.razon_social',
            'linguistic': True,
            'description': 'Razón social del cliente (búsqueda parcial, case-insensitive)'
        },
        {
            'field': 'cif',
            'type': 'string',
            'db_field': 'cliente.cif',
            'description': 'CIF/NIF del cliente (búsqueda exacta, case-insensitive)'
        },
        {
            'field': 'calle',
            'type': 'string',
            'db_field': 'cliente_direccion.calle',
            'linguistic': True,
            'description': 'Calle de la dirección del cliente'
        },
        {
            'field': 'cp',
            'type': 'string',
            'db_field': 'cliente_direccion.cp',
            'description': 'Código postal de la dirección del cliente'
        },
        {
            'field': 'latitud',
            'type': 'number',
            'db_field': 'cliente_direccion.latitud',
            'description': 'Latitud de la ubicación del cliente'
        },
        {
            'field': 'longitud',
            'type': 'number',
            'db_field': 'cliente_direccion.longitud',
            'description': 'Longitud de la ubicación del cliente'
        },
        {
            'field': 'idgrupo_cliente',
            'type': 'number',
            'db_field': 'cliente.idgrupo_cliente',
            'description': 'ID del grupo al que pertenece el cliente'
        },
        {
            'field': 'telefono',
            'type': 'string',
            'db_field': """
                cliente.idcliente in (
                    select cliente_telefono.idcliente
                    from cliente_telefono
                    where cliente_telefono.telefono like {__param__}
                        and cliente_telefono.idcliente = cliente.idcliente
                )
            """,
            'description': 'Número de teléfono del cliente (búsqueda parcial)'
        },
    ]
    default_sorter = [
        {'field': 'nombre', 'asc': True}
    ]
    sorter_desc = [
        {'field': 'nombre', 'db_field': 'cliente.nombre', 'label': 'Nombre'},
        {'field': 'razon_social', 'db_field': 'cliente.razon_social', 'label': 'Razón social'},
        {'field': 'cif', 'db_field': 'cliente.cif', 'label': 'NIF'},
    ]
