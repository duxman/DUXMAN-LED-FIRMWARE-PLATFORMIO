/*
 * duxman-led next
 * Licensed under the Apache License 2.0
 * File: firmware/src/services/OtaService.cpp
 */

#include "services/OtaService.h"

#include <LittleFS.h>
#include <Update.h>
#include <atomic>
#include <esp_ota_ops.h>
#include <esp_partition.h>
#include <esp_task_wdt.h>
#include <sdkconfig.h>

OtaService gOtaService;

namespace {
std::atomic<bool> gUpdateInProgress{false};

constexpr uint8_t kEspImageMagic = 0xE9;

// Ficheros del usuario que viven en LittleFS y no forman parte de littlefs.bin.
const char *const kUserFilePaths[] = {
    "/config.json",          "/state.json",          "/profiles.json",
    "/startup-profile.json", "/effects-persistence.json", "/user-palettes.json",
};
// Tope de RAM para la copia temporal de esos ficheros.
constexpr size_t kMaxPreservedBytes = 48 * 1024;

const esp_partition_t *filesystemPartition() {
  return esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_SPIFFS, nullptr);
}

void fillPartitionJson(JsonObject out, const esp_partition_t *partition) {
  if (partition == nullptr) {
    out["label"] = nullptr;
    out["sizeBytes"] = 0;
    return;
  }
  out["label"] = partition->label;
  out["address"] = partition->address;
  out["sizeBytes"] = partition->size;
}

const char *phaseName(OtaPhase phase) {
  switch (phase) {
    case OtaPhase::Running:
      return "running";
    case OtaPhase::Success:
      return "success";
    case OtaPhase::Error:
      return "error";
    case OtaPhase::Idle:
    default:
      return "idle";
  }
}
} // namespace

// arduino-esp32 marca la imagen nueva como valida nada mas arrancar salvo que esta
// funcion devuelva true. Devolvemos true para validarla nosotros tras kValidateAfterMs
// (OtaService::handle). Si el bootloader no tiene rollback, no tiene ningun efecto.
extern "C" bool verifyRollbackLater() {
  return true;
}

void OtaService::begin() {
  const esp_partition_t *running = esp_ota_get_running_partition();
  esp_ota_img_states_t state;
  if (running != nullptr && esp_ota_get_state_partition(running, &state) == ESP_OK &&
      state == ESP_OTA_IMG_PENDING_VERIFY) {
    pendingVerify_ = true;
    Serial.print("[ota] imagen nueva pendiente de validar en ");
    Serial.print(running->label);
    Serial.print("; se validara a los ");
    Serial.print(kValidateAfterMs / 1000);
    Serial.println(" s si no hay reinicio");
  }

  Serial.print("[ota] particion activa=");
  Serial.print(running != nullptr ? running->label : "?");
  Serial.print(" rollback=");
  Serial.println(rollbackSupported() ? "si" : "no");
}

void OtaService::handle(uint32_t nowMs) {
  if (!pendingVerify_ || nowMs < kValidateAfterMs) {
    return;
  }

  const esp_err_t result = esp_ota_mark_app_valid_cancel_rollback();
  pendingVerify_ = false;
  if (result == ESP_OK) {
    Serial.println("[ota] imagen nueva validada; rollback cancelado");
  } else {
    Serial.print("[ota] no se pudo validar la imagen: err=");
    Serial.println(static_cast<int>(result));
  }
}

bool OtaService::isUpdateInProgress() {
  return gUpdateInProgress.load();
}

bool OtaService::rollbackSupported() {
#if defined(CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE) || defined(CONFIG_APP_ROLLBACK_ENABLE)
  return true;
#else
  return false;
#endif
}

bool OtaService::parseTarget(const String &raw, OtaTarget *out) {
  String value = raw;
  value.trim();
  value.toLowerCase();
  if (value.isEmpty() || value == "firmware" || value == "app") {
    *out = OtaTarget::Firmware;
    return true;
  }
  if (value == "filesystem" || value == "littlefs" || value == "fs") {
    *out = OtaTarget::Filesystem;
    return true;
  }
  return false;
}

const char *OtaService::targetName(OtaTarget target) {
  return target == OtaTarget::Filesystem ? "filesystem" : "firmware";
}

void OtaService::setError(const char *code, String *error) {
  lastError_ = code;
  lastErrorDetail_ = Update.hasError() ? String(Update.errorString()) : String();
  phase_ = OtaPhase::Error;
  finishedAtMs_ = millis();
  if (error != nullptr) {
    *error = code;
  }
}

bool OtaService::beginUpdate(OtaTarget target, const String &fileName, String *error) {
  if (gUpdateInProgress.load()) {
    if (error != nullptr) *error = "update_in_progress";
    return false;
  }
  if (target == OtaTarget::Firmware && pendingVerify_) {
    // Con rollback activo, el IDF no deja escribir el otro hueco mientras la imagen
    // actual no este validada: ese hueco es la copia de seguridad.
    lastError_ = "pending_verify";
    lastErrorDetail_ = "";
    phase_ = OtaPhase::Error;
    if (error != nullptr) *error = "pending_verify";
    return false;
  }

  target_ = target;
  fileName_ = fileName;
  writtenBytes_ = 0;
  capacityBytes_ = 0;
  lastError_ = "";
  lastErrorDetail_ = "";
  startedAtMs_ = millis();
  finishedAtMs_ = 0;
  fsUnmounted_ = false;
  preserved_.clear();
  restoredFiles_ = 0;

  // Pausar render y escrituras antes de tocar la flash.
  gUpdateInProgress.store(true);
  phase_ = OtaPhase::Running;

  const int command = target == OtaTarget::Filesystem ? U_SPIFFS : U_FLASH;
  const esp_partition_t *partition = target == OtaTarget::Filesystem
                                         ? filesystemPartition()
                                         : esp_ota_get_next_update_partition(nullptr);
  if (partition == nullptr) {
    // Sin hueco OTA: la placa sigue con una tabla sin OTA (por ejemplo huge_app).
    gUpdateInProgress.store(false);
    setError("no_update_partition", error);
    return false;
  }
  capacityBytes_ = partition->size;

  if (target == OtaTarget::Filesystem) {
    preserveUserFiles();
    LittleFS.end();
    fsUnmounted_ = true;
  }

  if (!Update.begin(UPDATE_SIZE_UNKNOWN, command)) {
    Serial.print("[ota] Update.begin fallo: ");
    Serial.println(Update.errorString());
    abort("update_begin_failed");
    if (error != nullptr) *error = "update_begin_failed";
    return false;
  }

  Serial.print("[ota] inicio target=");
  Serial.print(targetName(target));
  Serial.print(" particion=");
  Serial.print(partition->label);
  Serial.print(" capacidad=");
  Serial.print(capacityBytes_);
  Serial.print(" fichero=");
  Serial.println(fileName_);
  return true;
}

bool OtaService::write(const uint8_t *data, size_t length, String *error) {
  if (phase_ != OtaPhase::Running) {
    if (error != nullptr) *error = lastError_.isEmpty() ? "update_not_started" : lastError_;
    return false;
  }

  // La subida bloquea la tarea de control durante varios segundos: alimentar el watchdog.
  esp_task_wdt_reset();

  if (target_ == OtaTarget::Firmware && writtenBytes_ == 0 && length > 0 && data[0] != kEspImageMagic) {
    abort("invalid_firmware_image");
    if (error != nullptr) *error = "invalid_firmware_image";
    return false;
  }

  if (writtenBytes_ + length > capacityBytes_) {
    abort("image_too_large");
    if (error != nullptr) *error = "image_too_large";
    return false;
  }

  const size_t written = Update.write(const_cast<uint8_t *>(data), length);
  if (written != length) {
    Serial.print("[ota] Update.write fallo: ");
    Serial.println(Update.errorString());
    abort("update_write_failed");
    if (error != nullptr) *error = "update_write_failed";
    return false;
  }

  writtenBytes_ += written;
  return true;
}

bool OtaService::finish(String *error) {
  if (phase_ != OtaPhase::Running) {
    if (error != nullptr) *error = lastError_.isEmpty() ? "update_not_started" : lastError_;
    return false;
  }

  if (writtenBytes_ == 0) {
    abort("empty_file");
    if (error != nullptr) *error = "empty_file";
    return false;
  }

  // end(true): acepta tamano desconocido; para firmware verifica la imagen
  // (cabecera, checksum y SHA) antes de cambiar la particion de arranque.
  if (!Update.end(true)) {
    Serial.print("[ota] Update.end fallo: ");
    Serial.println(Update.errorString());
    setError("update_end_failed", error);
    if (fsUnmounted_) {
      restoreUserFiles(true);
      fsUnmounted_ = false;
    }
    gUpdateInProgress.store(false);
    return false;
  }

  if (target_ == OtaTarget::Filesystem) {
    // Montar la imagen nueva y reponer la configuracion del usuario antes de reiniciar.
    if (!restoreUserFiles(false)) {
      Serial.println("[ota] aviso: la imagen nueva no monta; la configuracion no se ha podido reponer");
    }
    LittleFS.end();
    fsUnmounted_ = false;
  }

  phase_ = OtaPhase::Success;
  finishedAtMs_ = millis();
  Serial.print("[ota] completada target=");
  Serial.print(targetName(target_));
  Serial.print(" bytes=");
  Serial.print(writtenBytes_);
  Serial.print(" ms=");
  Serial.println(finishedAtMs_ - startedAtMs_);
  // gUpdateInProgress se mantiene a true: la placa se reinicia a continuacion.
  return true;
}

void OtaService::abort(const char *errorCode) {
  // Guardar el motivo de Update antes de abort(), que lo sustituye por "Aborted".
  lastErrorDetail_ = Update.hasError() ? String(Update.errorString()) : String();
  if (Update.isRunning()) {
    Update.abort();
  }
  lastError_ = errorCode;
  phase_ = OtaPhase::Error;
  finishedAtMs_ = millis();

  if (fsUnmounted_) {
    // Si la escritura llego a empezar, el filesystem puede haber quedado incompleto.
    // Se formatea si no monta y se repone la configuracion: la web se sirve entonces
    // desde el firmware y /update sigue disponible para volver a subir littlefs.bin.
    restoreUserFiles(true);
    fsUnmounted_ = false;
  }

  gUpdateInProgress.store(false);
  Serial.print("[ota] abortada: ");
  Serial.println(errorCode);
}

void OtaService::preserveUserFiles() {
  size_t totalBytes = 0;
  for (const char *path : kUserFilePaths) {
    if (!LittleFS.exists(path)) {
      continue;
    }
    File file = LittleFS.open(path, "r");
    if (!file) {
      continue;
    }
    const size_t size = file.size();
    if (totalBytes + size > kMaxPreservedBytes || size + 32 * 1024 > ESP.getFreeHeap()) {
      Serial.print("[ota] aviso: no cabe en RAM la copia de ");
      Serial.println(path);
      file.close();
      continue;
    }
    PreservedFile item;
    item.path = path;
    item.content.reserve(size + 1);
    while (file.available()) {
      item.content += static_cast<char>(file.read());
    }
    file.close();
    totalBytes += size;
    preserved_.push_back(item);
  }
  Serial.print("[ota] configuracion copiada a RAM: ficheros=");
  Serial.print(preserved_.size());
  Serial.print(" bytes=");
  Serial.println(totalBytes);
}

bool OtaService::restoreUserFiles(bool formatIfMountFails) {
  if (!LittleFS.begin(formatIfMountFails)) {
    return false;
  }
  restoredFiles_ = 0;
  for (const PreservedFile &item : preserved_) {
    File file = LittleFS.open(item.path, "w");
    if (!file) {
      Serial.print("[ota] no se pudo reponer ");
      Serial.println(item.path);
      continue;
    }
    file.print(item.content);
    file.close();
    ++restoredFiles_;
  }
  Serial.print("[ota] configuracion repuesta: ficheros=");
  Serial.println(restoredFiles_);
  preserved_.clear();
  return true;
}

void OtaService::fillStatusJson(JsonObject out) const {
  out["phase"] = phaseName(phase_);
  out["target"] = targetName(target_);
  out["fileName"] = fileName_;
  out["writtenBytes"] = writtenBytes_;
  out["capacityBytes"] = capacityBytes_;
  if (lastError_.isEmpty()) {
    out["lastError"] = nullptr;
  } else {
    out["lastError"] = lastError_;
  }
  if (!lastErrorDetail_.isEmpty()) {
    out["lastErrorDetail"] = lastErrorDetail_;
  }
  if (startedAtMs_ > 0) {
    const uint32_t endMs = finishedAtMs_ > 0 ? finishedAtMs_ : millis();
    out["durationMs"] = endMs - startedAtMs_;
  }
  if (target_ == OtaTarget::Filesystem && phase_ != OtaPhase::Idle) {
    out["restoredUserFiles"] = restoredFiles_;
  }
  out["pendingVerify"] = pendingVerify_;
  out["rollbackSupported"] = rollbackSupported();
  out["validateAfterMs"] = kValidateAfterMs;

  fillPartitionJson(out["runningPartition"].to<JsonObject>(), esp_ota_get_running_partition());
  fillPartitionJson(out["nextPartition"].to<JsonObject>(), esp_ota_get_next_update_partition(nullptr));
  fillPartitionJson(out["filesystemPartition"].to<JsonObject>(), filesystemPartition());
}
