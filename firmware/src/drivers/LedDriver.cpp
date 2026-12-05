/*
 * duxman-led next - v0.3.7-beta
 * Licensed under the Apache License 2.0
 * File: firmware/src/drivers/LedDriver.cpp
 * Last commit: 2c35a63 - 2026-04-28
 * Version: 1.0.0
 * Ultima modificacion: 2026-12-05 19:14 +01:00
 * Funcion: base comun de los drivers LED: configuracion de salidas, limite de
 * potencia, frame logico (sin limite) y envio por salida con showCount.
 * Ultimo cambio: T-16 (RF-7) frameColors_ guarda el color sin limite; outputLevels_ sigue limitado.
 */

#include "drivers/LedDriver.h"

#include <cstring>

namespace {
LedDriverType parseLedType(const String &value) {
	if (value == "digital") {
		return LedDriverType::Digital;
	}
	if (value == "ws2812b") {
		return LedDriverType::Ws2812b;
	}
	if (value == "ws2811") {
		return LedDriverType::Ws2811;
	}
	if (value == "ws2813") {
		return LedDriverType::Ws2813;
	}
	if (value == "ws2815") {
		return LedDriverType::Ws2815;
	}
	if (value == "sk6812") {
		return LedDriverType::Sk6812;
	}
	if (value == "tm1814") {
		return LedDriverType::Tm1814;
	}
	return LedDriverType::Unknown;
}

LedDriverColorOrder parseColorOrder(const String &value) {
	if (value == "RGB") {
		return LedDriverColorOrder::RGB;
	}
	if (value == "GRB") {
		return LedDriverColorOrder::GRB;
	}
	if (value == "BRG") {
		return LedDriverColorOrder::BRG;
	}
	if (value == "RBG") {
		return LedDriverColorOrder::RBG;
	}
	if (value == "GBR") {
		return LedDriverColorOrder::GBR;
	}
	if (value == "BGR") {
		return LedDriverColorOrder::BGR;
	}
	if (value == "RGBW") {
		return LedDriverColorOrder::RGBW;
	}
	if (value == "GRBW") {
		return LedDriverColorOrder::GRBW;
	}
	if (value == "R") {
		return LedDriverColorOrder::R;
	}
	if (value == "G") {
		return LedDriverColorOrder::G;
	}
	if (value == "B") {
		return LedDriverColorOrder::B;
	}
	if (value == "W") {
		return LedDriverColorOrder::W;
	}
	return LedDriverColorOrder::Unknown;
}

bool isRgbwOutput(LedDriverType ledType, LedDriverColorOrder colorOrder) {
	return ledType == LedDriverType::Sk6812 || ledType == LedDriverType::Tm1814 ||
				 colorOrder == LedDriverColorOrder::RGBW || colorOrder == LedDriverColorOrder::GRBW;
}
} // namespace

LedDriver::~LedDriver() {
	releaseFrameCache();
}

void LedDriver::configure(const GpioConfig &config) {
	outputCount_ = config.outputCount > kMaxLedOutputs ? kMaxLedOutputs : config.outputCount;
	level_ = 0;
	powerLimitScale_ = 1.0f;
	logicalPixelCount_ = 0;

	for (uint8_t i = 0; i < kMaxLedOutputs; ++i) {
		outputs_[i] = LedDriverOutputConfig();
		outputLevels_[i] = 0;
		outputLogicalCounts_[i] = 0;
		outputOffsets_[i] = 0;
	}

	uint32_t totalAddressableLeds = 0;

	for (uint8_t i = 0; i < outputCount_; ++i) {
		const LedOutput &source = config.outputs[i];
		LedDriverOutputConfig &target = outputs_[i];
		target.enabled = source.pin >= 0 && source.ledCount > 0;
		target.id = source.id;
		target.pin = source.pin;
		target.ledCount = source.ledCount;
		target.ledType = parseLedType(source.ledType);
		target.colorOrder = parseColorOrder(source.colorOrder);
		target.isDigital = target.ledType == LedDriverType::Digital;
		target.isRgbw = isRgbwOutput(target.ledType, target.colorOrder);
		if (target.enabled) {
			outputOffsets_[i] = logicalPixelCount_;
			outputLogicalCounts_[i] = (target.isDigital || !isAddressableType(target.ledType)) ? 1 : target.ledCount;
			logicalPixelCount_ += outputLogicalCounts_[i];
		}
		if (target.enabled && !target.isDigital && isAddressableType(target.ledType)) {
			totalAddressableLeds += target.ledCount;
		}
	}

	releaseFrameCache();
	if (logicalPixelCount_ > 0) {
		frameColors_ = new uint32_t[logicalPixelCount_];
		if (frameColors_ != nullptr) {
			memset(frameColors_, 0, sizeof(uint32_t) * logicalPixelCount_);
		}
	}

	if (config.power.powerLimitEnabled && totalAddressableLeds > 0) {
		const float worstCaseCurrentmA = static_cast<float>(totalAddressableLeds) *
				static_cast<float>(config.power.milliAmpsPerLedBase);
		if (worstCaseCurrentmA > 0.0f) {
			const float scale = static_cast<float>(config.power.maxTotalCurrentmA) / worstCaseCurrentmA;
			powerLimitScale_ = min(1.0f, max(0.02f, scale));
		}
	}
}

void LedDriver::show() {
	// El volcado pedido con scheduleShowLog() vale para todas las salidas de
	// este show() y se consume aqui, solo si el backend esta inicializado
	// (igual que antes de T-12 en NeoPixelBus).
	logCurrentShow_ = logNextShow_ && isInitialized();
	if (logCurrentShow_) {
		logNextShow_ = false;
	}

	for (uint8_t i = 0; i < outputCount_; ++i) {
		if (!outputs_[i].enabled) {
			continue;
		}
		if (showOutput(i)) {
			++showCounts_[i];
		}
	}

	logCurrentShow_ = false;
}

uint32_t LedDriver::showCount(uint8_t outputIndex) const {
	if (outputIndex >= kMaxLedOutputs) {
		return 0;
	}
	return showCounts_[outputIndex];
}

void LedDriver::resetShowCounts() {
	for (uint8_t i = 0; i < kMaxLedOutputs; ++i) {
		showCounts_[i] = 0;
	}
}

void LedDriver::setAll(uint8_t level) {
	setAllColor((static_cast<uint32_t>(level) << 16) |
							(static_cast<uint32_t>(level) << 8) |
							static_cast<uint32_t>(level));
}

void LedDriver::setAllColor(uint32_t color) {
	level_ = colorLevel(color);
	for (uint8_t i = 0; i < outputCount_; ++i) {
		setOutputColor(i, color);
	}
}

void LedDriver::setOutputLevel(uint8_t outputIndex, uint8_t level) {
	setOutputColor(outputIndex,
								 (static_cast<uint32_t>(level) << 16) |
								 (static_cast<uint32_t>(level) << 8) |
								 static_cast<uint32_t>(level));
}

void LedDriver::setOutputColor(uint8_t outputIndex, uint32_t color) {
	if (outputIndex >= outputCount_) {
		return;
	}
	const uint32_t limitedColor = applyPowerLimit(color);
	outputLevels_[outputIndex] = colorLevel(limitedColor);

	if (frameColors_ == nullptr || outputLogicalCounts_[outputIndex] == 0) {
		return;
	}

	const uint32_t offset = outputOffsets_[outputIndex];
	const uint16_t logicalCount = outputLogicalCounts_[outputIndex];
	// frameColors_ guarda el color sin limite (T-16, RF-7): la transicion mezcla
	// sobre el y el limite se aplica una sola vez, al escribir el bus.
	for (uint16_t pixelIndex = 0; pixelIndex < logicalCount; ++pixelIndex) {
		frameColors_[offset + pixelIndex] = color;
	}
}

void LedDriver::setPixelColor(uint8_t outputIndex, uint16_t pixelIndex, uint32_t color) {
	if (outputIndex >= outputCount_) {
		return;
	}

	const uint32_t limitedColor = applyPowerLimit(color);
	outputLevels_[outputIndex] = colorLevel(limitedColor);

	if (frameColors_ == nullptr || outputLogicalCounts_[outputIndex] == 0) {
		return;
	}

	uint16_t logicalIndex = 0;
	if (supportsPerPixelColor(outputIndex)) {
		if (pixelIndex >= outputLogicalCounts_[outputIndex]) {
			return;
		}
		logicalIndex = pixelIndex;
	}

	frameColors_[outputOffsets_[outputIndex] + logicalIndex] = color;  // sin limite (T-16)
}

uint16_t LedDriver::outputLogicalPixelCount(uint8_t outputIndex) const {
	if (outputIndex >= outputCount_) {
		return 0;
	}
	return outputLogicalCounts_[outputIndex];
}

uint32_t LedDriver::outputPixelColor(uint8_t outputIndex, uint16_t pixelIndex) const {
	if (frameColors_ == nullptr || outputIndex >= outputCount_) {
		return 0;
	}

	const uint16_t logicalCount = outputLogicalCounts_[outputIndex];
	if (logicalCount == 0) {
		return 0;
	}

	uint16_t logicalIndex = 0;
	if (supportsPerPixelColor(outputIndex)) {
		if (pixelIndex >= logicalCount) {
			return 0;
		}
		logicalIndex = pixelIndex;
	}

	return frameColors_[outputOffsets_[outputIndex] + logicalIndex];
}

const LedDriverOutputConfig &LedDriver::outputConfig(uint8_t outputIndex) const {
	static const LedDriverOutputConfig kEmpty;
	if (outputIndex >= outputCount_) {
		return kEmpty;
	}
	return outputs_[outputIndex];
}

uint8_t LedDriver::outputLevel(uint8_t outputIndex) const {
	if (outputIndex >= outputCount_) {
		return 0;
	}
	return outputLevels_[outputIndex];
}

bool LedDriver::supportsPerPixelColor(uint8_t outputIndex) const {
	if (outputIndex >= outputCount_) {
		return false;
	}

	const LedDriverOutputConfig &output = outputConfig(outputIndex);
	return output.enabled && !output.isDigital && isAddressableType(output.ledType);
}

uint8_t LedDriver::colorLevel(uint32_t color) {
	const uint8_t red = static_cast<uint8_t>((color >> 16) & 0xFF);
	const uint8_t green = static_cast<uint8_t>((color >> 8) & 0xFF);
	const uint8_t blue = static_cast<uint8_t>(color & 0xFF);
	return max(red, max(green, blue));
}

bool LedDriver::isAddressableType(LedDriverType ledType) {
	return ledType == LedDriverType::Ws2812b || ledType == LedDriverType::Ws2811 ||
				 ledType == LedDriverType::Ws2813 || ledType == LedDriverType::Ws2815 ||
				 ledType == LedDriverType::Sk6812 || ledType == LedDriverType::Tm1814;
}

uint32_t LedDriver::applyPowerLimit(uint32_t color) const {
	if (powerLimitScale_ >= 0.999f) {
		return color;
	}

	const uint8_t r = static_cast<uint8_t>((color >> 16) & 0xFF);
	const uint8_t g = static_cast<uint8_t>((color >> 8) & 0xFF);
	const uint8_t b = static_cast<uint8_t>(color & 0xFF);

	const uint8_t rr = static_cast<uint8_t>(static_cast<float>(r) * powerLimitScale_ + 0.5f);
	const uint8_t gg = static_cast<uint8_t>(static_cast<float>(g) * powerLimitScale_ + 0.5f);
	const uint8_t bb = static_cast<uint8_t>(static_cast<float>(b) * powerLimitScale_ + 0.5f);
	return (static_cast<uint32_t>(rr) << 16) |
				 (static_cast<uint32_t>(gg) << 8) |
				 static_cast<uint32_t>(bb);
}

void LedDriver::releaseFrameCache() {
  delete[] frameColors_;
  frameColors_ = nullptr;
}
