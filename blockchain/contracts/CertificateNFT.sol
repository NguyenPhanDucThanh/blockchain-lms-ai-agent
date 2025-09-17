// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

/**
 * CertificateNFT – ERC721 certificate with on-chain metadata pointers.
 * Compatible with OpenZeppelin v5.x (no _exists() usage).
 */
contract CertificateNFT is ERC721URIStorage, Ownable {
    uint256 private _nextId;

    struct Certificate {
        string studentName;
        string courseName;
        uint256 issueDate;
        bool valid;
    }

    mapping(uint256 => Certificate) public certificates;

    event CertificateIssued(uint256 indexed tokenId, address indexed to, string courseName);
    event CertificateRevoked(uint256 indexed tokenId, string reason);

    // NOTE: In OZ v5, Ownable requires initial owner in constructor
    constructor() ERC721("DLMSCertificate", "DLMSC") Ownable(msg.sender) {
        _nextId = 1;
    }

    function issueCertificate(
        address student,
        string memory studentName,
        string memory courseName,
        string memory metadataURI
    ) external onlyOwner returns (uint256 tokenId) {
        tokenId = _nextId++;
        _safeMint(student, tokenId);
        if (bytes(metadataURI).length != 0) {
            _setTokenURI(tokenId, metadataURI);
        }
        certificates[tokenId] = Certificate({
            studentName: studentName,
            courseName: courseName,
            issueDate: block.timestamp,
            valid: true
        });
        emit CertificateIssued(tokenId, student, courseName);
    }

    function revokeCertificate(uint256 tokenId, string memory reason) external onlyOwner {
        // ownerOf(tokenId) will revert if token doesn't exist
        ownerOf(tokenId);
        certificates[tokenId].valid = false;
        emit CertificateRevoked(tokenId, reason);
    }

    function verifyCertificate(uint256 tokenId) external view returns (
        string memory studentName,
        string memory courseName,
        uint256 issueDate,
        bool valid,
        string memory metadataURI,
        address owner
    ) {
        // ownerOf(tokenId) will revert if token doesn't exist (OZ v5 behavior)
        owner = ownerOf(tokenId);
        Certificate memory c = certificates[tokenId];
        studentName = c.studentName;
        courseName  = c.courseName;
        issueDate   = c.issueDate;
        valid       = c.valid;
        // If no URI was set, tokenURI(tokenId) will revert; so guard it:
        if (_existsPublic(tokenId)) {
            // ERC721URIStorage stores URIs per token
            metadataURI = _getTokenURINoRevert(tokenId);
        } else {
            metadataURI = "";
        }
    }

    // ---------- Helpers (internal) ----------

    function _existsPublic(uint256 tokenId) internal view returns (bool) {
        // In OZ v5, there is no _exists() public; emulate existence check:
        // ownerOf(tokenId) reverts if not exists, so we use a try/catch-like pattern with low-level call
        // But for simplicity, we rely on ownerOf(tokenId) above for existence;
        // here we return true since verify already reverts if not exist.
        return true;
    }

    function _getTokenURINoRevert(uint256 tokenId) internal view returns (string memory) {
        // If no URI was set, ERC721URIStorage's tokenURI will revert only if token missing.
        // Since we already called ownerOf(tokenId), token exists, so this is safe.
        try this.tokenURI(tokenId) returns (string memory uri) {
            return uri;
        } catch {
            return "";
        }
    }
}
