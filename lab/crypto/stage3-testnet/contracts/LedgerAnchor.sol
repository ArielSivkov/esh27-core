// SPDX-License-Identifier: MIT
// עוגן לפנקס העיר: רושם על השרשרת את ה-hash של ראש הפנקס (append-only, שרשרת SHA-256 offchain).
// אין כאן כסף, אין טוקן, אין payable. רק מפרסם מורשה כותב; כל אחד יכול לאמת שהפנקס לא נכתב מחדש.
pragma solidity 0.8.24;

import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

contract LedgerAnchor is Ownable {
    struct Anchor { bytes32 head; uint64 seq; uint64 at; }

    mapping(bytes32 => Anchor[]) private anchors;   // ledgerId => היסטוריה
    mapping(address => bool) public publisher;

    event Anchored(bytes32 indexed ledgerId, uint64 indexed seq, bytes32 head, address indexed by);
    event PublisherSet(address indexed who, bool allowed);

    error NotPublisher();
    error SeqNotIncreasing();
    error EmptyHead();

    constructor(address owner_) Ownable(owner_) {}

    function setPublisher(address who, bool allowed) external onlyOwner {
        publisher[who] = allowed;
        emit PublisherSet(who, allowed);
    }

    /// @notice רושם ראש פנקס חדש. seq חייב לעלות ממש — אי אפשר "לחזור אחורה" או לדרוס היסטוריה.
    function anchor(bytes32 ledgerId, bytes32 head, uint64 seq) external {
        if (!publisher[msg.sender]) revert NotPublisher();
        if (head == bytes32(0)) revert EmptyHead();
        Anchor[] storage a = anchors[ledgerId];
        if (a.length > 0 && seq <= a[a.length - 1].seq) revert SeqNotIncreasing();
        a.push(Anchor(head, seq, uint64(block.timestamp)));
        emit Anchored(ledgerId, seq, head, msg.sender);
    }

    function count(bytes32 ledgerId) external view returns (uint256) { return anchors[ledgerId].length; }

    function latest(bytes32 ledgerId) external view returns (Anchor memory) {
        Anchor[] storage a = anchors[ledgerId];
        require(a.length > 0, "none");
        return a[a.length - 1];
    }

    function at(bytes32 ledgerId, uint256 i) external view returns (Anchor memory) { return anchors[ledgerId][i]; }
}
