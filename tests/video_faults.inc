// Optional fault injection for the headless UKNCBTL test only.
// There are no frame, graphic, or pixel edits. These functions are used
// at the two memory reads performed by the old back-reference decoder.
namespace VideoReadTest {
    const char* setting = getenv("UKNC_READ_TEST");
    const unsigned mode = setting ? (unsigned)atoi(setting) : 0;
    unsigned directReads = 0, directChanged = 0, wordReads = 0;
    struct Report {
        ~Report() {
            fprintf(stderr, "mode=%u reads=%u changed=%u words=%u\n",
                    mode, directReads, directChanged, wordReads);
        }
    } report;

    // Identify game execution by the entry instruction, not by bank mode.
    bool inGame(CMotherboard *b) {
        return b->GetRAMWord(0, 0x400) == 0106427 &&
               b->GetPPU()->GetPC() >= 0x400 && b->GetPPU()->GetPC() < 0x8000;
    }
    uint8_t readByte(CMotherboard *b, uint16_t address, uint8_t normal) {
        ++directReads;
        uint8_t value = normal;
        if (mode & 1) value = b->GetROMByte(address - 0x8000);
        if (mode & 2) value = (address & 0x1000) ? 0x00 : 0xff;
        if (value != normal) ++directChanged;
        return value;
    }
    uint16_t readPlanes(uint16_t address, uint16_t normal) {
        // These are the two starting bytes of the first overlapping
        // runs on the old disk. 0x3e86 is inferred from the eight-color
        // index sequence 1,7,7,5,5,5,1,3 with plane 0 set to all ones.
        // This is a hypothesis, not a measured value on the hardware.
        if ((mode & 4) && (address == 0x8000 || address == 0x8007)) {
            ++wordReads;
            return 0x3e86;
        }
        return normal;
    }
}
