// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/// @title EvidenceRegistry
/// @notice Anchors evidence file hashes immutably. Deliberately minimal --
/// only a hash, a case reference, who recorded it, and when. The actual
/// evidence file is never stored on-chain; blockchains are an expensive,
/// terrible place to store files and an excellent place to store small,
/// tamper-evident proofs about files stored elsewhere.
contract EvidenceRegistry {
    struct EvidenceRecord {
        bytes32 fileHash;
        uint256 caseId;
        address recordedBy;
        uint256 timestamp;
        bool exists;
    }

    // Keyed by our own application's evidence_id, so there's a direct 1:1
    // lookup with no separate on-chain counter to keep in sync.
    mapping(uint256 => EvidenceRecord) public records;

    event EvidenceRecorded(
        uint256 indexed evidenceId,
        bytes32 fileHash,
        uint256 caseId,
        address recordedBy,
        uint256 timestamp
    );

    /// @notice Records a hash exactly once per evidenceId. Write-once by
    /// design -- if this could be overwritten, it would provide no
    /// tamper-evidence guarantee at all.
    function recordEvidence(uint256 evidenceId, bytes32 fileHash, uint256 caseId) external {
        require(!records[evidenceId].exists, "Evidence already recorded");

        records[evidenceId] = EvidenceRecord({
            fileHash: fileHash,
            caseId: caseId,
            recordedBy: msg.sender,
            timestamp: block.timestamp,
            exists: true
        });

        emit EvidenceRecorded(evidenceId, fileHash, caseId, msg.sender, block.timestamp);
    }

    function getRecord(uint256 evidenceId)
        external
        view
        returns (bytes32 fileHash, uint256 caseId, address recordedBy, uint256 timestamp, bool exists)
    {
        EvidenceRecord memory r = records[evidenceId];
        return (r.fileHash, r.caseId, r.recordedBy, r.timestamp, r.exists);
    }
}
