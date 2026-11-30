"""Portuguese labels used by the Excel exports of the admin reports."""

ACTION_LABELS = {
    "create": "Criação",
    "update": "Edição",
    "status_change": "Mudança de status",
    "billing": "Faturamento",
    "delete": "Exclusão",
    "flag": "Flag",
    "login": "Login",
    "login_failed": "Falha de login",
    "password_change": "Troca de senha",
}

ENTITY_LABELS = {
    "export": "Ficha de exportação",
    "import": "Ficha de importação",
    "deconsolidation": "Ficha de desconsolidação",
    "client": "Cliente",
    "port": "Porto",
    "user": "Usuário",
    "note": "Nota",
    "file": "Anexo",
    "auth": "Autenticação",
}

RECORD_TYPE_LABELS = {
    "export": "Exportação",
    "import": "Importação",
    "deconsolidation": "Desconsolidação",
}

STATUS_LABELS = {
    # comuns
    "in_progress": "Em Andamento",
    "completed": "Concluído",
    "cancelled": "Cancelado",
    "protocolado": "Protocolado",
    "agendado_inspecao": "Agendado Inspeção",
    "aguardando_chegada_navio": "Aguardando Chegada do Navio",
    "aguardando_mais_informacoes": "Aguardando Mais Informações",
    "aguardando_data_vistoria": "Aguardando Data de Vistoria",
    # exportação
    "aguardando_certificado": "Aguardando Certificado",
    "deferido": "Deferido",
    "embarcado_aguardando_documento": "Embarcado/Aguardando Documento",
    "aguardando_autorizacao_lacre": "Aguardando Autorização/Lacre",
    # importação
    "mapa_tfa": "Mapa TFA",
    "comex_solicitado": "Comex Solicitado",
    "faturamento_solicitado": "Faturamento Solicitado",
    "agendamento": "Agendamento",
    "aguardando_ati": "Aguardando/ATI",
    "aguardando_plmi_tela_verde": "Aguardo PLMI/Tela Verde",
    "aguardando_programacao": "Aguardo Programação",
    "dsa_registrada": "DSA Registrada",
    # desconsolidação
    "aguardando_chegada_documento": "Aguardando Chegada de Documento",
    "agendamento_apresentacao": "Agendamento de Apresentação",
    "aguardando_liberacao": "Aguardando Liberação",
    "liberacao_realizada": "Liberação Realizada",
}

SERVICE_LABELS = {
    "vistoria_receita_federal": "Vistoria Receita Federal",
    "coleta_e_entrega_de_lacre": "Coleta e Entrega de Lacre",
    "vistoria_mapa_coleta": "Vistoria MAPA/Coleta",
    "vistoria_anuentes": "Vistoria Anuentes",
    "comex": "Comex",
    "liberacao_retirada_de_bl_e_docs": "Liberação/Retirada de BL e Docs",
    "fornecimento_de_navio_oleo": "Fornecimento de Navio/Óleo",
    "mapa_sistema": "MAPA Sistema",
    "lpco_x_vistoria_x_cf_csi": "LPCO × Vistoria × CF/CSI",
    "registro_despacho": "Registro/Despacho",
    "outros": "Outros",
    "retirada": "Retirada",
    "liberacao": "Liberação",
}

ENUM_VALUE_LABELS = {
    "maritimo": "Marítimo",
    "aereo": "Aéreo",
    "importacao": "Importação",
    "exportacao": "Exportação",
    "vegetal": "Vegetal",
    "animal": "Animal",
    "admin": "Administrador",
    "manager": "Gerente",
    "collaborator": "Colaborador",
    "red": "Vermelha",
    "yellow": "Amarela",
}

FIELD_LABELS = {
    "reference": "Referência",
    "date": "Data",
    "status": "Status",
    "vessel": "Navio",
    "port_id": "Porto",
    "eta": "ETA",
    "etb": "ETB",
    "ets": "ETS",
    "shipping_company": "Armador",
    "collaborator_id": "Colaborador",
    "client_id": "Cliente",
    "finalized_at": "Finalizado em",
    "completed_at": "Concluído em",
    "billing_completed": "Faturado",
    "observations": "Observações",
    "map_type": "Tipo de Mapa",
    "selected_unit": "Unidade Selecionada",
    "exporter": "Exportador",
    "lpco": "LPCO",
    "booking": "Booking",
    "services": "Serviços",
    "due_25br": "25BR Vencimento",
    "ddl_carga": "DDL Carga",
    "et5": "ET5",
    "cargo_type": "Tipo de Carga",
    "new_seal": "Novo Lacre",
    "inspection_date": "Data de Inspeção",
    "comex_released_date": "Data Liberação Comex",
    "modality": "Modalidade",
    "importer": "Importador",
    "ce_mercante": "CE Mercante",
    "awb_bl": "AWB/BL",
    "di_duimp_dta": "DI/DUIMP/DTA",
    "numero_li": "Número LI",
    "dta": "DTA",
    "dtc": "DTC",
    "containers": "Contêineres",
    "carrier": "Transportadora",
    "local_ioa": "Local IOA",
    "lpco_packaging": "LPCO Embalagem",
    "lpco_number": "Número LPCO",
    "map_packaging_released": "Mapa Embalagem Liberado",
    "cargo_presence_date": "Data Presença de Carga",
    "released_at": "Liberado em",
    "comex_informed_date": "Data Informação Comex",
    "comex_released": "Comex Liberado",
    "guide_sent": "Guia Enviada",
    "consignee": "Consignatário",
    "master_bl": "AWB/BL Master",
    "house_bl": "AWB/BL House",
    "agency": "Agência",
    # cadastros
    "name": "Nome",
    "cnpj": "CNPJ",
    "email": "E-mail",
    "phone": "Telefone",
    "address": "Endereço",
    "notes": "Observações",
    "is_active": "Ativo",
    "full_name": "Nome completo",
    "role": "Perfil",
    "content": "Conteúdo",
    "original_filename": "Arquivo",
    "flag": "Flag",
    "created_at": "Criado em",
    "updated_at": "Atualizado em",
}


def field_label(field: str | None) -> str:
    if not field:
        return ""
    return FIELD_LABELS.get(field, field)


def value_label(field: str | None, value: str | None) -> str | None:
    """Translate raw stored values (enums, booleans, service lists) to Portuguese."""
    if value is None:
        return None
    if value in ("true", "True"):
        return "Sim"
    if value in ("false", "False"):
        return "Não"
    if field == "status":
        return STATUS_LABELS.get(value, value)
    if field == "services":
        return ", ".join(SERVICE_LABELS.get(v.strip(), v.strip()) for v in value.split(",") if v.strip())
    return ENUM_VALUE_LABELS.get(value, value)
