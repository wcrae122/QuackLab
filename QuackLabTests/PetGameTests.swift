import XCTest
@testable import QuackLab

final class PetGameTests: XCTestCase {
    func testFeedIncreasesAndCapsFullness() {
        var game = PetGame()
        game.fullness = 92
        let reaction = game.perform(.feed)
        XCTAssertEqual(game.fullness, 100)
        XCTAssertEqual(reaction.animation, .happy)
        XCTAssertEqual(reaction.text, "啊姆啊姆～")

        let again = game.perform(.feed)
        XCTAssertEqual(game.fullness, 100)
        XCTAssertEqual(again.text, "吃不下啦～")
    }

    func testWalkMakesDucklingHungry() {
        var game = PetGame()
        game.fullness = 30
        let reaction = game.perform(.walk)
        XCTAssertEqual(game.fullness, 22)
        XCTAssertEqual(reaction.animation, .walk)
        XCTAssertTrue(game.isHungry)
        XCTAssertEqual(game.idleBubble.text, "肚子餓了…")
    }

    func testPettingRaisesMoodAndBond() {
        var game = PetGame()
        game.mood = 50
        let reaction = game.perform(.pet)
        XCTAssertEqual(game.mood, 62)
        XCTAssertEqual(game.bond, 1)
        XCTAssertEqual(reaction.text, "再摸摸我嘛～")
    }

    func testBondLevelUpReplacesReactionText() {
        var game = PetGame()
        game.bond = 14
        let reaction = game.perform(.sleep)
        XCTAssertEqual(game.level, 2)
        XCTAssertEqual(game.levelTitle, "黏人小鴨")
        XCTAssertEqual(reaction.animation, .sleep)
        XCTAssertEqual(reaction.text, "升等！Lv.2 黏人小鴨")
    }

    func testResetRestoresInitialState() {
        var game = PetGame()
        game.fullness = 10
        game.mood = 5
        game.bond = 70
        game.reset()
        XCTAssertEqual(game, PetGame())
    }
}
