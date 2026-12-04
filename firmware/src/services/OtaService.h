/*
 * duxman-led next
 * Licensed under the Apache License 2.0
 * File: firmware/src/services/OtaService.h
 *
 * Actualizacion OTA por HTTP (firmware y filesystem LittleFS).
 * - La subida llega por POST /api/v1/system/update (multipart) y se escribe con Update.
 * - Mientras dura, el render y las escrituras en flash quedan en pausa (isUpdateInProgress()).
 * - Validacion de la imagen nueva: si el bootloader tiene rollback activo, la imagen se
 *   marca como valida tras kValidateAfterMs de funcionamiento; si antes se reinicia
 *   (cuelgue, watchdog), el bootloader vuelve a la imagen anterior.
 */

#pragma once

#include <Arduino.h>
#include <ArduinoJson.h>
#include <vector>

enum class OtaTarget : uint8_t {
  Firmware = 0,
  Filesystem = 1,
};

enum class OtaPhase : uint8_t {
  Idle = 0,
  Running = 1,
  Success = 2,
  Error = 3,
};

class OtaService {
public:
  // Tiempo de funcionamiento tras el que una imagen nueva se da por buena.
  static constexpr uint32_t kValidateAfterMs = 60000;

  void begin();
  void handle(uint32_t nowMs);

  // Ciclo de una subida. Devuelven false y rellenan error (codigo estable de la API).
  bool beginUpdate(OtaTarget target, const String &fileName, String *error);
  bool write(const uint8_t *data, size_t length, String *error);
  bool finish(String *error);
  void abort(const char *errorCode);

  // Bandera global consultada por las tareas de control y render.
  static bool isUpdateInProgress();

  OtaPhase phase() const { return phase_; }
  OtaTarget target() const { return target_; }
  const String &lastError() const { return lastError_; }
  const String &lastErrorDetail() const { return lastErrorDetail_; }
  bool pendingVerify() const { return pendingVerify_; }
  static bool rollbackSupported();
  static bool parseTarget(const String &raw, OtaTarget *out);
  static const char *targetName(OtaTarget target);

  // Estado completo para GET /api/v1/system/update.
  void fillStatusJson(JsonObject out) const;

private:
  struct PreservedFile {
    String path;
    String content;
  };

  void setError(const char *code, String *error);
  // Al actualizar el filesystem se reescribe toda la particion: la configuracion del
  // usuario (red, GPIO, perfiles, paletas, estado) se copia a RAM y se repone despues.
  void preserveUserFiles();
  bool restoreUserFiles(bool formatIfMountFails);

  std::vector<PreservedFile> preserved_;
  uint8_t restoredFiles_ = 0;

  OtaPhase phase_ = OtaPhase::Idle;
  OtaTarget target_ = OtaTarget::Firmware;
  String fileName_;
  String lastError_;
  String lastErrorDetail_;
  size_t writtenBytes_ = 0;
  size_t capacityBytes_ = 0;
  uint32_t startedAtMs_ = 0;
  uint32_t finishedAtMs_ = 0;
  bool pendingVerify_ = false;
  bool fsUnmounted_ = false;
};

extern OtaService gOtaService;
