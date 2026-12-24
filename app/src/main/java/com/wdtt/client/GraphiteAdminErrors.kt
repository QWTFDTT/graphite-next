package com.wdtt.client

/** Never echo arbitrary server response text: it may contain credentials. */
fun graphiteAdminMutationError(status: Int, code: String?): String {
    val quota = code?.let { Regex("USER_LIMIT_REACHED:([0-9]{1,6})").matchEntire(it)?.groupValues?.get(1) }
        ?: code?.let { Regex("password limit reached \\(max ([0-9]{1,6})\\)").matchEntire(it)?.groupValues?.get(1) }
    if (status == 409 && quota != null) return "Достигнут лимит сервера: $quota пользователей. Отвязка устройств не освобождает места пользователей. Обновите сервер или удалите только ненужный доступ."
    return when (status) {
        409 -> "Сервер отклонил изменение (HTTP 409). Обновите список. Возможен лимит пользователей; отвязка устройств его не меняет. Повторное создание автоматически не выполняется."
        401, 403 -> "Сервер не подтвердил права администратора. Проверьте подключение к серверу."
        429 -> "Слишком много запросов. Подождите и повторите вручную."
        else -> "Изменение не подтверждено сервером: HTTP $status. Обновите список перед повторной попыткой."
    }
}
