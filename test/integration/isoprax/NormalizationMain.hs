module Main (main) where

import Data.Char (chr, ord)
import qualified Data.Text as Text
import Pack.Isoprax.TextNormalization (asciiLowerTrim, asciiTrim)
import Text.Read (readMaybe)

main :: IO ()
main = getContents >>= mapM_ check . lines
  where
    check line = case readMaybe line :: Maybe [Int] of
      Nothing -> fail "expected a list of scalar values"
      Just points ->
        let input = Text.pack (map chr points)
            codes = map ord . Text.unpack
         in print (codes (asciiTrim input), codes (asciiLowerTrim input))
