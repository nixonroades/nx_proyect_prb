from django.db import models


class Empleado(models.Model):
    idempleado = models.IntegerField(primary_key=True)
    nombre = models.CharField(max_length=250)
    apellido1 = models.CharField(max_length=250)
    apellido2 = models.CharField(max_length=250)
    calle = models.CharField(max_length=250, blank=True, null=True)
    num = models.CharField(max_length=20, blank=True, null=True)
    localidad = models.CharField(max_length=250, blank=True, null=True)
    cp = models.CharField(max_length=20, blank=True, null=True)
    provincia = models.CharField(max_length=250, blank=True, null=True)
    telefono1 = models.CharField(max_length=250, blank=True, null=True)
    telefono2 = models.CharField(max_length=250, blank=True, null=True)
    dni = models.CharField(max_length=15, blank=True, null=True)
    # foto = models.BinaryField(blank=True, null=True)
    nss = models.CharField(max_length=30, blank=True, null=True)
    fnacimiento = models.DateField(blank=True, null=True)
    numhijos = models.IntegerField(blank=True, null=True)
    oficina = models.CharField(max_length=4, blank=True, null=True)
    control = models.CharField(max_length=2, blank=True, null=True)
    ncuenta = models.CharField(max_length=10, blank=True, null=True)
    email = models.CharField(max_length=255, blank=True, null=True)
    # TODO Firma empleado
    # firma = models.BinaryField(blank=True, null=True)
    email_personal = models.CharField(max_length=255, blank=True, null=True)
    escritura_notarial = models.CharField(max_length=1000, blank=True, null=True)
    nombre_carpeta = models.CharField(max_length=250, blank=True, null=True)
    iban = models.CharField(max_length=34, blank=True, null=True)
    bic = models.CharField(max_length=11, blank=True, null=True)
    bloquea_edicion = models.NullBooleanField()
    bloquea_borrado = models.NullBooleanField()
    codigo = models.CharField(max_length=50)
    externo = models.BooleanField()
    anios_experiencia = models.IntegerField(blank=True, null=True)
    disponible_hextra = models.BooleanField()
    disponible_desplazamiento = models.BooleanField()
    fcaducidad_dni = models.DateField(blank=True, null=True)
    discapacidad = models.BooleanField(blank=True, null=True)
    grado_discapacidad = models.FloatField(blank=True, null=True)
    fantiguedad = models.DateField(blank=True, null=True)
    vehiculo_propio = models.BooleanField()
    especialidad_formacion = models.CharField(max_length=100, blank=True, null=True)
    sexo = models.CharField(max_length=1, blank=True, null=True)
    codigo_exportacion_nomina = models.CharField(max_length=20, blank=True, null=True)
    nombre_y_apellido = models.CharField(max_length=1000)

    def __str__(self):
        return self.nombre_y_apellido

    class Meta:
        db_table = 'empleado'
        managed = False
        ordering = ['nombre_y_apellido']


class ProveedorAuth(models.Model):
    # La clasificación está en v_proveedor_auth_clasif
    CLASIFICACION_EMPRESA = 1
    CLASIFICACION_ACTIVE_DIRECTORY = 2
    id = models.IntegerField(primary_key=True, db_column='idproveedor_auth')
    estado = models.IntegerField()
    clasificacion = models.IntegerField(db_column='idproveedor_auth_clasif')

    class Meta:
        db_table = 'proveedor_auth'


class UsuarioSistemaManager(models.Manager):

    def get_by_natural_key(self, login):
        return self.get(login=login)


class UsuarioSistema(models.Model):
    idusuariosistema = models.IntegerField(primary_key=True)
    idempleado = models.ForeignKey(Empleado, models.DO_NOTHING, db_column='idempleado', blank=True, null=True)
    login = models.CharField(max_length=20, unique=True)
    password = models.CharField(max_length=20)
    nombre = models.CharField(max_length=100, blank=True)
    email = models.CharField(max_length=150, blank=True, null=True)
    proveedor_auth = models.ForeignKey(ProveedorAuth, db_column='idproveedor_auth', on_delete=models.DO_NOTHING)
    estado = models.IntegerField()

    is_anonymous = False
    is_authenticated = True

    USERNAME_FIELD = 'login'
    REQUIRED_FIELDS = []

    objects = UsuarioSistemaManager()

    def __str__(self):
        return self.login

    def is_active(self):
        return self.estado > 0

    def is_staff(self):
        return True

    def save(self, *args, **kwargs):
        # Evitar error al grabar last_login
        # https://groups.google.com/forum/#!msg/django-developers/E-cJf-kvHvE/rsib41PPKvoJ
        pass

    def check_password(self, raw_password):
        return raw_password == self.password

    def set_password(self, raw_password):
        pass

    def has_perm(self, perm, obj=None):
        return True

    def has_module_perms(self, app_label):
        return True

    class Meta:
        db_table = 'usuariosistema'
        managed = False
        ordering = ['login']


class TokenUsuarioSistema(models.Model):
    id = models.IntegerField(primary_key=True, db_column='idusuariosistema_token')
    token = models.CharField(max_length=250, unique=True)
    usuario = models.OneToOneField(UsuarioSistema, on_delete=models.DO_NOTHING, db_column='idusuariosistema')
    creacion = models.DateTimeField(auto_now_add=True, db_column='fcreacion')

    def __str__(self):
        return self.token

    class Meta:
        db_table = 'usuariosistema_token'
